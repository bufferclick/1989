"""Diagnostic for the existing signed APK. Run the real menu path at the AVD's
physical resolution; on a missed event, inspect the *still running* activity.
"""

import re
import runpy
import sys
import time
from pathlib import Path

s = runpy.run_path("tests/device-smoke.py")["scenario"]
g = s.__globals__
adb = g["adb"]
last = None


def traced(*args):
    global last
    if args[:3] == ("shell", "input", "tap"):
        last = args[3:]
    return adb(*args)


def note(name, msg):
    print(
        "::notice title=" + name + "::" + str(msg).replace("\n", " ")[:2700], flush=True
    )


def frame_time():
    surfaces = adb("shell", "dumpsys", "SurfaceFlinger", "--list").splitlines()
    surface = next(
        (l for l in surfaces if "grannylegacyrm" in l and "(BLAST)" in l), ""
    )
    if not surface:
        return surfaces[-10:]
    return [
        surface,
        adb("shell", f'dumpsys SurfaceFlinger --latency "{surface}"')
        .strip()
        .splitlines()[-2:],
    ]


g["awake"]()
adb("shell", "setprop", "debug.rustlegacy.input", "1")
adb("install", sys.argv[1])
g["watch"] = g["LiveLog"]()
g["adb"] = traced
try:
    s("phone", "540x960", True)
except Exception:
    note("Failing logical tap", last)
    w = adb("shell", "dumpsys", "window", "displays")
    note(
        "Focused display",
        [
            l.strip()[:300]
            for l in w.splitlines()
            if "mCurrentFocus" in l or "mFocusedApp" in l or "mRotation=" in l
        ][:8],
    )
    top = adb("shell", "dumpsys", "activity", "top")
    Path("device-ui/activity-top.txt").write_text(top)
    note(
        "Native input stage",
        [
            l.strip()
            for l in top.splitlines()
            if re.search(
                "mPendingInputEvent|InputStage|mStopped=|mHasWindowFocus|mViewVisibility",
                l,
            )
        ][-25:],
    )
    note("Presented at timeout", frame_time())

    def after(*cmd):
        start = len(g["watch"].lines)
        adb("shell", "input", *cmd)
        time.sleep(0.8)
        note(
            "After " + str(cmd),
            [
                l.strip().split("RustStdoutStderr:")[-1]
                for l in g["watch"].lines[start:]
                if "Legacy" in l
            ][-8:],
        )
        note("Last swap", frame_time())

    if last:
        after("tap", *last)
    after("tap", 196, 265)
    after("keyevent", "KEYCODE_BACK")
    after("tap", 53, 508)
    g["shot"]("after-retry")
    Path("device-ui/app-trace.txt").write_text("".join(g["watch"].lines))
    raise
finally:
    g["watch"].proc.terminate()
