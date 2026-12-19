"""Trace an undelivered gesture on the running activity, without restarting it."""

import collections
import re
import runpy
import subprocess
import sys
import threading
import time
from pathlib import Path

s = runpy.run_path("tests/device-smoke.py")["scenario"]
g = s.__globals__
adb = g["adb"]
panel = tuple(map(int, sys.argv[2].split("x")))
last = None
missing = 0


def note(name, entries):
    print(
        "::notice title=" + name + "::" + str(entries).replace("\n", " ")[:3600],
        flush=True,
    )


def tap(x, y):
    global last
    t = float(adb("shell", "cat", "/proc/uptime").split()[0])
    last = (x, y, t)
    for pressed in (1, 0):
        reply = adb("emu", "event", "mouse", panel[0] - 1 - y, x, 0, pressed)
        assert "OK" in reply, reply
        if pressed:
            time.sleep(0.08)


def traced(*args):
    global last
    if args[:3] == ("shell", "input", "tap"):
        tap(*args[3:])
        return ""
    last = None
    return adb(*args)


g["awake"]()
adb("shell", "setprop", "debug.rustlegacy.input", "1")
adb("install", sys.argv[1])
g["watch"] = g["LiveLog"]()
g["adb"] = traced
wait = g["watch"].wait
out = Path("device-ui")
recent = collections.deque(maxlen=22000)
log = subprocess.Popen(
    ["adb", "logcat", "-v", "monotonic", "-T", "1"],
    stdout=subprocess.PIPE,
    text=True,
    errors="replace",
)


def read():
    for l in log.stdout:
        recent.append(l)


threading.Thread(target=read, daemon=True).start()
adb("shell", "atrace", "--async_start", "-b", 16384, "input", "view")


def observe(rx, seconds):
    global missing
    try:
        return wait(rx, seconds)
    except AssertionError:
        new = g["watch"].lines[g["watch"].start :]
        if (
            last is None
            or "LegacyScene" not in rx
            or any("LegacyPointer" in l for l in new)
        ):
            raise
        x, y, t = last
        missing += 1
        note("Missing native touch", last)
        d = subprocess.check_output(
            ["adb", "shell", "atrace", "--async_stop", "input", "view"], timeout=40
        ).decode(errors="replace")
        (out / "input.trace").write_text(d)
        nearby = [
            l
            for l in d.splitlines()
            if (m := re.search(r"\s(\d+\.\d+):", l))
            and t - 0.15 <= float(m[1]) < t + 1.0
        ]
        (out / "gesture.trace").write_text("\n".join(nearby))
        note(
            "Dispatched to",
            [
                l.split("tracing_mark_write:")[-1].strip()
                for l in nearby
                if re.search(
                    r"[Ii]nput[Ee]vent|[Mm]otion|[Tt]ouch|[Cc]hannel|[Ii]nput[Ss]tage|[Ii]nput[Tt]arget",
                    l,
                )
            ][:45],
        )
        clocklog = list(recent)
        seg = [
            l
            for l in clocklog
            if (m := re.search(r"^\s*(\d+\.\d+)\s", l))
            and t - 0.3 <= float(m[1]) < t + 1.5
        ]
        (out / "gesture-logcat.txt").write_text("".join(seg))
        note(
            "Policy at tap",
            [
                l.strip()[:350]
                for l in seg
                if re.search(
                    r"touch|input|drop|obscur|intercept|occlu|transition|focus|notif|toast|reject|stylus|motion|cancel",
                    l,
                    re.I,
                )
            ][:18],
        )
        note(
            "Trace coverage",
            (len(nearby), len(seg), d.splitlines()[15:16], clocklog[-1][:90]),
        )
        # Continue diagnostics on the *same* screen. The job still fails at the
        # end if the first gesture didn't arrive.
        tap(x, y)
        return wait(rx, seconds)


g["watch"].wait = observe
try:
    s("phone", sys.argv[2], True)
    if missing:
        raise AssertionError(f"{missing} original gestures not delivered")
finally:
    (out / "app-trace.txt").write_text("".join(g["watch"].lines))
    g["watch"].proc.terminate()
    log.terminate()
