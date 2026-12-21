"""Time presented buffers for one Android SurfaceFlinger layer, without changing phone settings.

A compatibility runtime can submit duplicate images. This measures its surface, not
unique game simulation frames. Use an active game view, with frame generation off.
"""

import argparse
import json
import math
import re
import shlex
import statistics
import subprocess
import sys
import time
from bisect import bisect_left, bisect_right
from itertools import pairwise
from pathlib import Path

PKG = "com.buffer.grannylegacyrm"  # preserve the prototype CLI default
THERMAL = ("NONE", "LIGHT", "MODERATE", "SEVERE", "CRITICAL", "EMERGENCY", "SHUTDOWN")
NS = 1_000_000_000


def sf(command):
    return subprocess.check_output(
        ["adb", "shell", "dumpsys SurfaceFlinger " + command], text=True, timeout=10
    )


def package_layers(text, package):
    if not re.fullmatch(r"[A-Za-z][\w]*(?:\.[A-Za-z][\w]*)+", package, re.ASCII):
        raise ValueError("Expected an Android package name")
    owner = re.compile(r"(?<![\w.])" + re.escape(package) + r"(?![\w.])")
    return [s for s in text.splitlines() if owner.search(s)]


def thermal_status(text):
    # Report only Android's aggregate severity, never sensor dumps or identifiers.
    m = re.search(r"(?im)^\s*Thermal Status:\s*([0-6])[ \t]*$", text)
    return THERMAL[int(m[1])] if m else None


def read_thermal():
    try:
        return thermal_status(
            subprocess.check_output(
                ["adb", "shell", "dumpsys thermalservice"],
                text=True,
                timeout=4,
                stderr=subprocess.DEVNULL,
            )
        )
    except (OSError, subprocess.SubprocessError):
        return None


def parse_history(text):
    # FrameTracker columns: desiredPresentTime, actualPresentTime, frameReadyTime.
    # Zero is an empty entry; INT64_MAX is a pending, unsignalled fence.
    lines = text.splitlines()
    if not lines or not lines[0].strip().isdigit():
        raise ValueError(
            "Layer latency history unavailable. Use a Perfetto FrameTimeline trace instead."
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
        timestamps.extend(window[-1:])  # baseline only, not a timed frame
    elif window and window[-1] != timestamps[-1]:
        if timestamps[-1] not in window:
            raise ValueError(
                "History discontinuity (ring wrapped or surface replaced). No reliable rate."
            )
        timestamps.extend(window[window.index(timestamps[-1]) + 1 :])


def stats(history, target):
    intervals = sorted((b - a) / 1e6 for a, b in pairwise(history))
    if not intervals or intervals[0] <= 0:
        raise ValueError("Need increasing presentation timestamps")
    n = len(intervals)
    span = (history[-1] - history[0]) / NS
    return {
        "seconds": round(span, 3),
        "intervals": n,
        "fps": round(n / span, 2),
        "medianMs": round(statistics.median(intervals), 3),
        "p95Ms": round(intervals[math.ceil(n * 0.95) - 1], 3),
        "p99Ms": round(intervals[math.ceil(n * 0.99) - 1], 3),
        "worstMs": round(intervals[-1], 3),
        # Small vsync jitter isn't a dropped frame. This is a count of long intervals,
        # not a claim about exactly how many frames the Windows game rendered.
        "over1_5Budgets": sum(ms > 1.5 * 1000 / target for ms in intervals),
    }


def capture(layer, seconds, target):
    history = []
    command = "--latency " + shlex.quote(layer)
    start = last_update = time.monotonic()
    while True:
        text = sf(command)
        count = len(history)
        extend(history, parse_history(text))
        now = time.monotonic()
        if len(history) > count:
            last_update = now
        elif now - last_update > 5:
            raise ValueError(
                "No fresh presents for 5 s (stall, wrong layer or history unavailable). No sustained result."
            )
        remaining = start + seconds - now
        if remaining <= 0:
            break
        # Most SurfaceFlinger history buffers have 128 slots. Leave headroom, but
        # don't run dumpsys a dozen times per second during a ten-minute 60 Hz test.
        period = int(text.splitlines()[0]) / NS
        time.sleep(min(remaining, max(0.08, min(0.4, 48 * period))))

    # The baseline may be from a menu or from minutes before capture started.
    fresh = history[1:]
    allowance = min(2, max(0.5, 0.1 * seconds))
    if (
        len(fresh) < 3
        or not seconds - allowance
        <= (fresh[-1] - fresh[0]) / NS
        <= now - start + allowance
    ):
        raise ValueError(
            "Fresh frames do not cover the requested duration. Select the active game buffer; use Perfetto if unavailable."
        )
    report = {
        "measurement": "surface buffer presents",
        "targetFps": target,
        "requestedSeconds": seconds,
        "overall": stats(fresh, target),
    }
    if fresh[-1] - fresh[0] >= 120 * NS:
        # Include the interval crossing each boundary so that a stall isn't hidden.
        report["firstMinute"] = stats(
            fresh[: bisect_left(fresh, fresh[0] + 60 * NS) + 1], target
        )
        report["lastMinute"] = stats(
            fresh[bisect_right(fresh, fresh[-1] - 60 * NS) - 1 :], target
        )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    arg = parser.add_mutually_exclusive_group(required=True)
    arg.add_argument(
        "--list", action="store_true", help="List this package's candidate layers"
    )
    arg.add_argument("--layer", help="Exact active game buffer layer from --list")
    parser.add_argument(
        "--package",
        default=PKG,
        help="Use com.winlator for the original Windows player",
    )
    parser.add_argument("--seconds", type=float, default=10)
    parser.add_argument(
        "--target-fps",
        type=int,
        default=360,
        help="Comparison budget only; never sets a frame rate",
    )
    parser.add_argument(
        "--out", type=Path, help="Optional new local JSON report (summaries only)"
    )
    opts = parser.parse_args()
    if not 1 <= opts.seconds <= 1200 or not 1 <= opts.target_fps <= 1000:
        parser.error("Choose 1–1200 seconds and a positive target FPS up to 1000.")
    if opts.out and opts.out.exists():
        parser.error("Choose a new report path; existing files are kept.")
    layers = package_layers(sf("--list"), opts.package)
    if opts.list:
        print(
            "\n".join(layers) or "No matching layer. Open the game on the phone first."
        )
        return
    if opts.layer not in layers:
        parser.error("Layer must match a current package-specific name from --list.")
    before = read_thermal()
    if before in THERMAL[3:]:
        raise ValueError(
            f"Android reports {before} thermal status. Stop the game and let the phone cool."
        )
    print(
        f"Measuring while you play for {opts.seconds:g} s. Budget: {1000 / opts.target_fps:.2f} ms. Stop if the phone gets too hot.",
        flush=True,
    )
    report = capture(opts.layer, opts.seconds, opts.target_fps)
    report.update(thermalBefore=before, thermalAfter=read_thermal())
    print(json.dumps(report, indent=2))
    if opts.out:
        with opts.out.open("x", encoding="utf-8") as f:
            f.write(json.dumps(report, indent=2) + "\n")
    if report["thermalAfter"] in THERMAL[3:]:
        print(
            "Stop the game and let the phone cool before another run.", file=sys.stderr
        )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, subprocess.SubprocessError, OSError) as exc:
        sys.exit(str(exc))
