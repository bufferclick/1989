"""Capture a single held contact in an ALREADY RUNNING, focused Android game.
Doesn't install/start a game, create inventory, select a hit or declare a pass.
The operator must enter the original house, aim at a real pickup and identify
its on-screen hand button first. The game must have focus before sending DOWN;
a pending UP is still sent on failure so a contact is not left held.
"""

import argparse
import json
import re
import struct
import subprocess
import time
from pathlib import Path


def adb(serial, *args):
    return subprocess.check_output(["adb", "-s", serial, *args], timeout=20)


def capture(serial, package, x, y, out, hold=0.5, run=adb):
    if (
        not re.fullmatch(r"[A-Za-z][\w.]+", package)
        or min(x, y) < 0
        or not 0.1 <= hold <= 5
    ):
        raise ValueError(
            "Need a package, nonnegative screen coordinates and a 0.1..5 s hold interval"
        )
    if out.exists() or out.is_symlink():
        raise ValueError("Choose a new evidence directory")

    def focus():
        # Do not record screenshots of an unrelated app or send it a DOWN.
        windows = run(serial, "shell", "dumpsys", "window", "windows").decode(
            errors="replace"
        )
        focus_line = next(
            (line for line in windows.splitlines() if "mCurrentFocus=Window{" in line),
            "",
        )
        if not re.search(r"\s" + re.escape(package) + r"/[^\s}]+", focus_line):
            raise ValueError("The requested game does not have window focus")
        pid = run(serial, "shell", "pidof", "-s", package).strip()
        if not re.fullmatch(rb"\d+", pid):
            raise ValueError("No live game PID")
        return pid.decode()

    pid = focus()
    out.mkdir(parents=True, exist_ok=False)
    start = time.monotonic_ns()
    events = []

    def mark(label):
        events.append(
            {"event": label, "elapsed_ms": (time.monotonic_ns() - start) / 1e6}
        )

    def frame(name):
        if focus() != pid:
            raise ValueError("Game process changed during capture")
        png = run(serial, "exec-out", "screencap", "-p")
        if (
            not png.startswith(b"\x89PNG\r\n\x1a\n")
            or len(png) < 33
            or png[12:16] != b"IHDR"
        ):
            raise ValueError("No PNG returned by screencap")
        w, h = struct.unpack(">II", png[16:24])
        if x >= w or y >= h:
            raise ValueError(f"Contact outside the {w}x{h} screen")
        if focus() != pid:
            raise ValueError("Window focus changed during screencap")
        (out / name).write_bytes(png)
        mark(name)

    def edge(phase):
        mark("sending " + phase)
        run(serial, "shell", "input", "motionevent", phase, str(x), str(y))
        mark("adb returned from " + phase)

    report = {
        "package": package,
        "pid": pid,
        "contact": [x, y],
        "events": events,
        "status": "incomplete",
    }
    try:
        frame("before.png")
        try:
            edge("DOWN")
            frame("held-first.png")
            time.sleep(hold)
            frame("still-held.png")
        finally:
            # Release even if a screenshot fails, times out or is interrupted.
            edge("UP")
        time.sleep(hold)
        frame("after-up.png")
        report["status"] = "captured; human scene and inventory review required"
    finally:
        (out / "sequence.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--serial", required=True)
    p.add_argument("--package", default="org.grannylegacy.portdiagnostic")
    p.add_argument(
        "--hold", type=float, default=0.5, help="seconds between held screenshots"
    )
    p.add_argument("x", type=int)
    p.add_argument("y", type=int)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    print(capture(**vars(a))["status"])
