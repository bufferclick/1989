"""Measure actual present intervals for ONE named Android SurfaceFlinger layer.

Unlike the in-app HUD this measures compositor timestamps, not app submissions.
It does not change the display mode, clear system stats, or guess a game layer.
"""

import argparse
import math
import shlex
import statistics
import subprocess
import sys
import time
from itertools import pairwise

PKG = "com.buffer.grannylegacyrm"


def sf(command):
    return subprocess.check_output(
        ["adb", "shell", "dumpsys SurfaceFlinger " + command], text=True, timeout=10
    )


def parse_history(text):
    # FrameTracker columns: desiredPresentTime, actualPresentTime, frameReadyTime.
    # Zero is an empty entry; INT64_MAX is a pending, unsignalled fence.
    lines = text.splitlines()
    if not lines or not lines[0].strip().isdigit():
        raise ValueError(
            "Layer latency history unavailable on this device. Use a Perfetto FrameTimeline trace instead."
        )
    actual = set()
    for line in lines[1:]:
        cols = line.split()
        if len(cols) == 3 and cols[1].isdigit():
            ns = int(cols[1])
            if 0 < ns < 2**63 - 1:
                actual.add(ns)
    return sorted(actual)


def extend(timestamps, window):
    if not timestamps:
        # Do not count earlier frames from before the benchmark began.
        timestamps.extend(window[-1:])
    elif window and window[-1] != timestamps[-1]:
        if timestamps[-1] not in window:
            raise ValueError(
                "History discontinuity (ring wrapped or surface was replaced). No reliable rate for this sample."
            )
        timestamps.extend(window[window.index(timestamps[-1]) + 1 :])


def measure(layer, seconds):
    history = []
    command = "--latency " + shlex.quote(layer)
    end = time.monotonic() + seconds
    while True:
        extend(history, parse_history(sf(command)))
        remaining = end - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(0.08, remaining))
    if len(history) < 3 or (history[-1] - history[0]) * 1e-9 < seconds * 0.8:
        raise ValueError(
            "No sustained fresh present history. Keep the title animating and select its buffer layer; if unavailable, use Perfetto."
        )
    intervals = sorted((b - a) / 1e6 for a, b in pairwise(history))
    span = (history[-1] - history[0]) * 1e-9
    print(
        f"{len(intervals)} presented intervals in {span:.3f} s: {len(intervals) / span:.1f} FPS"
    )
    print(
        f"Frame interval: median {statistics.median(intervals):.2f} ms, p95 {intervals[math.ceil(0.95 * len(intervals)) - 1]:.2f} ms (360 Hz budget: 2.78 ms)"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    arg = parser.add_mutually_exclusive_group(required=True)
    arg.add_argument(
        "--list",
        action="store_true",
        help="List this app's candidate layers on the connected phone",
    )
    arg.add_argument("--layer", help="Exact active title buffer layer from --list")
    parser.add_argument("--seconds", type=float, default=10.0)
    options = parser.parse_args()
    layers = [s for s in sf("--list").splitlines() if PKG in s]
    if options.list:
        print(
            "\n".join(layers)
            or "No game layer. Open the title on the connected phone first."
        )
        return
    if options.layer not in layers:
        parser.error("Layer must match a current, package-specific name from --list.")
    if not 1.0 <= options.seconds <= 120.0:
        parser.error("Choose 1–120 seconds.")
    measure(options.layer, options.seconds)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, subprocess.SubprocessError, OSError) as e:
        sys.exit(str(e))
