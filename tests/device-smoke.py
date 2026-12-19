"""Exercise the signed NativeActivity through real screen taps, Back, captured
pixels and OS lifecycle events. There is no automation API inside the APK.
"""

import re
import subprocess
import sys
import threading
import time
from io import BytesIO
from pathlib import Path

from handset_input import PKG, await_game_window, finger
from house_input import check as check_house
from launch_timing import adb, awake, compare, focus
from PIL import Image, ImageChops, ImageStat
from touch_layout import check as check_touch_layout

ACT = PKG + "/android.app.NativeActivity"
OUT = Path("device-ui")
OUT.mkdir(exist_ok=True)


class LiveLog:
    def __init__(self):
        self.lines = []
        self.cv = threading.Condition()
        self.start = 0
        self.proc = subprocess.Popen(
            ["adb", "logcat", "-T", "1", "-s", "RustStdoutStderr:I"],
            stdout=subprocess.PIPE,
            text=True,
            errors="replace",
            bufsize=1,
        )
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.proc.stdout:
            with self.cv:
                self.lines.append(line)
                self.cv.notify_all()

    def mark(self):
        with self.cv:
            self.start = len(self.lines)

    def wait(self, rx, timeout):
        end = time.monotonic() + timeout
        with self.cv:
            while True:
                for line in reversed(self.lines[self.start :]):
                    m = re.search(rx, line)
                    if m:
                        return m
                remaining = end - time.monotonic()
                if remaining <= 0:
                    raise AssertionError(
                        f"No {rx!r}. Last scene events: "
                        + "".join(self.lines[-5:])[-1000:]
                    )
                self.cv.wait(remaining)


watch = None


def shot(name=None):
    png = subprocess.check_output(["adb", "exec-out", "screencap", "-p"], timeout=15)
    if name:
        (OUT / (name + ".png")).write_bytes(png)
    return Image.open(BytesIO(png)).convert("RGB")


def wait(rx, seconds=13):
    return watch.wait(rx, seconds)


def scenario(label, size, full, cutout=False, api="OpenGL ES", switch_to=None):
    adb("shell", "am", "force-stop", PKG)
    adb("shell", "wm", "size", "reset")
    assert f"Physical size: {size}" in adb("shell", "wm", "size"), (
        f"Expected native {size} panel"
    )
    if cutout:
        avail = adb("shell", "cmd", "overlay", "list")
        match = re.search(
            r"com\.android\.internal\.display\.cutout\.emulation\.tall\b", avail
        )
        if not match:
            raise AssertionError("Cutout emulator overlay unavailable")
        adb("shell", "cmd", "overlay", "enable-exclusive", "--category", match[0])
        time.sleep(1.2)
    watch.mark()
    start = adb("shell", "am", "start", "-W", "-n", ACT)
    wait(r"LegacyScene FirstPart \|[^\n]*api=" + re.escape(api))
    # Do not steal emulator CPU with repeated screen captures while measuring pacing.
    dt = int(wait(r"LegacyIdle intervals=120 elapsed_ms=(\d+)", 25)[1])
    m = wait(r"LegacyScene FirstPart \| surface=(\d+)x(\d+) cutout=\[(.*?)\]")
    w, h = int(m[1]), int(m[2])
    insets = list(map(float, m[3].split(",")))
    lift = float(wait(r"LegacyScene FirstPart \|[^\n]*footer_lift=([0-9.]+)")[1])
    screen = shot(label + "-hall")
    assert screen.size == (w, h), (screen.size, w, h, "system bars or letterbox")
    want = sorted(map(int, size.split("x")))
    assert [h, w] == want, (w, h, size)
    if cutout:
        print(
            "::notice title=Wide display::" + str((screen.size, w, h, insets)),
            flush=True,
        )
        assert max(insets) > 0, ("simulated camera cutout not delivered", insets)
    left, top, right, bottom = insets
    sw = w - left - right
    sh = h - top - bottom
    s = min(sw / 1920, sh / 1080)

    def point(x, y, a=0.5, b=0.5):
        return (
            round(left + x * s + (sw - 1920 * s) * a),
            round(top + y * s + (sh - 1080 * s) * b - (lift if b == 1 else 0)),
        )

    def tap(x, y, expected, a=0.5, b=0.5, state="", held=False, resumed=False):
        print(f"tap {point(x, y, a, b)} -> {expected} {state}", flush=True)
        xy = point(x, y, a, b)
        turn = await_game_window((*xy, w, h), settle=0.65 if resumed else 0.12)
        watch.mark()
        rx = "LegacyScene " + re.escape(expected) + r" \|[^\n]*" + state
        finger(
            *xy,
            w,
            h,
            turn,
            while_down=(lambda: wait(rx)) if held else None,
        )
        if not held:
            wait(rx)
        time.sleep(0.35)

    def back(expected):
        await_game_window()
        watch.mark()
        adb("shell", "input", "keyevent", 4)
        wait("LegacyScene " + re.escape(expected) + r" \|")
        time.sleep(0.35)

    # Full-bleed hall and distinctive PC title art, not a blank surface/log-only success.
    assert sum(ImageStat.Stat(screen).stddev) > 40
    title = screen.crop((*point(1120, 80, 1, 0), *point(1820, 380, 1, 0)))
    assert title.convert("L").getextrema()[1] > 155
    sub = screen.crop((*point(1180, 443, 1, 0), *point(1930, 501, 1, 0))).convert("L")
    assert sum(sub.histogram()[175:]) > 80, (
        "Subtitle font did not render white over the PC hall"
    )
    # Non-interactive green digits live below the footer controls, not over them.
    meter = screen.crop(
        (
            int(left + 22 * s),
            int(h - bottom - 49 * s),
            int(left + 146 * s),
            int(h - bottom - 10 * s),
        )
    )
    assert (
        sum(1 for r, g, b in meter.getdata() if g > 145 and g - r > 40 and g - b > 22)
        > 8
    ), "missing green FPS digits"
    region = (int(w * 0.46), int(h * 0.32), int(w * 0.53), int(h * 0.66))
    first = screen.crop(region)
    diffs = []
    for _ in range(4):
        time.sleep(0.14)
        pic = shot().crop(region)
        diffs.append(sum(ImageStat.Stat(ImageChops.difference(first, pic)).mean))
    assert max(diffs) > 1.0, ("no hallway motion in presented pixels", diffs)
    frame = wait(r"LegacyFirstFrame ms=(\d+)")[1]
    fps = 120000 / max(dt, 1)
    total = re.search(r"TotalTime:\s*(\d+)", start)
    line = f"{label}: {w}×{h}, cutout {insets}, native first swap {frame} ms, am start -W {total[1] if total else 'n/a'} ms, 120 title swap intervals in {dt} ms ({fps:.1f}/s)"
    print("::notice title=Signed APK on emulator::" + line, flush=True)
    with (OUT / "timing.txt").open("a") as f:
        print(line, file=f)
    tap(
        391, 530, "SecondPart", 0, 0.5, held=True
    )  # Must change before UP, not after it.
    response = int(wait(r"LegacyInputFrame scene=SecondPart us=(\d+)")[1]) / 1000
    print(
        f"::notice title=Held Play contact::{label} ({api}): {response:.1f} ms from native DOWN handling to successful Options submission, before lift. Excludes OS delivery and scanout.",
        flush=True,
    )
    shot(label + "-options")
    tap(1724, 155, "SecondPart", 1, 0.5, "diff=3")
    required = shot(label + "-extreme")
    cx, cy = point(377, 239, 0, 0.5)
    box = required.crop(
        (cx - round(16 * s), cy - round(15 * s), cx + round(16 * s), cy + round(15 * s))
    )
    assert 110 <= max(box.convert("L").getdata()) <= 180, (
        "required Granny checkbox was not gray"
    )
    tap(
        1482, 651, "SecondPart", 1, 0.5, "preset=6"
    )  # second position = random (PC ID 6)
    tap(1524, 651, "SecondPart", 1, 0.5, "preset=1")
    tap(1066, 391, "PartVisuals", 0, 0.5)
    tap(1710, 93, "Advanced", 1, 0)
    shot(label + "-advanced")
    if switch_to:
        tap(1199, 558, "Advanced")
        tap(1456, 985, "PartVisuals", state="api=" + re.escape(switch_to))
    else:
        back("PartVisuals")
    tap(1510, 874, "PartVisuals")
    back("SecondPart")
    tap(1683, 987, "LoadItUpPart", 1, 1)
    tap(963, 987, "House", 0.5, 1, state="api=" + re.escape(switch_to or api))
    check_house(
        label, switch_to or api, w, h, insets, lift, watch, wait, shot, back, tap
    )
    if full or switch_to == "Vulkan":
        check_touch_layout(
            label, switch_to or api, w, h, insets, lift, watch, wait, shot
        )
    if full:
        tap(290, 97, "ShopMain", 0, 0)
        shot("shop")
        back("FirstPart")
        tap(705, 97, "ProMenu", 0, 0)
        shot("achievements")
        tap(1830, 60, "ProMenu", 1, 0)
        back("FirstPart")
        tap(1794, 960, "Game Jolt", 1, 1)
        back("FirstPart")
        tap(106, 1016, "FirstPart", 0, 1, "flags=true")
        tap(145, 874, "FirstPart", 0, 1, "lang=ES flags=false")
        tap(391, 530, "SecondPart", 0, 0.5)
        back("FirstPart")
        tap(100, 1016, "FirstPart", 0, 1, "lang=ES flags=true")
        tap(145, 655, "FirstPart", 0, 1, "lang=EN flags=false")
        # Read the non-default language back on a new Activity/process as well.
        tap(106, 1016, "FirstPart", 0, 1, "lang=EN flags=true")
        tap(145, 874, "FirstPart", 0, 1, "lang=ES flags=false")
        adb("shell", "am", "force-stop", PKG)
        watch.mark()
        adb("shell", "am", "start", "-W", "-n", ACT)
        wait(r"LegacyScene FirstPart \|[^\n]*lang=ES flags=false")
        tap(100, 1016, "FirstPart", 0, 1, "lang=ES flags=true")
        tap(145, 655, "FirstPart", 0, 1, "lang=EN flags=false")
        tap(391, 530, "SecondPart", 0, 0.5)
        pid = adb("shell", "pidof", PKG).strip()
        adb("shell", "input", "keyevent", "KEYCODE_HOME")
        time.sleep(0.7)
        watch.mark()
        adb("shell", "am", "start", "-W", "-n", ACT)
        wait(r"LegacyScene SecondPart \|")
        assert adb("shell", "pidof", PKG).strip() == pid, (
            "Home/resume unexpectedly restarted the process"
        )
        tap(1683, 987, "LoadItUpPart", 1, 1, resumed=True)
        print(
            "::notice title=Handset checks::Spanish to English after Back, saved Spanish after process restart, Home/resume from Options and a subsequent tap all passed.",
            flush=True,
        )
    if cutout:
        adb("shell", "cmd", "overlay", "disable", match[0])


if __name__ == "__main__":
    try:
        awake()
        case = sys.argv[2]
        if case == "startup":
            compare(next(Path("baseline").glob("RustLegacy*.apk")), sys.argv[1], OUT)
        else:
            adb("shell", "setprop", "debug.rustlegacy.input", "1")
            adb("install", "-r", sys.argv[1])
            watch = LiveLog()
            if case == "vulkan":
                scenario("select-vulkan", "540x960", False, switch_to="Vulkan")
                scenario(
                    "vulkan", "540x960", False, api="Vulkan", switch_to="OpenGL ES"
                )
            elif case == "16x9":
                scenario(case, "540x960", True)
            elif case == "wide-cutout":
                scenario(case, "480x1068", True, True)
            else:
                raise ValueError(case)
    except Exception as e:
        print(
            "::error title=APK smoke test::" + str(e).replace("\n", " ")[:2200],
            flush=True,
        )
        print("::notice title=Window focus::" + focus(), flush=True)
        if watch:
            (OUT / "app-trace.txt").write_text("".join(watch.lines))
            print(
                "::notice title=Last application inputs::"
                + " | ".join(
                    l.strip()
                    for l in [
                        l
                        for l in watch.lines
                        if "LegacyPointer" in l or "LegacyScene" in l
                    ][-9:]
                ),
                flush=True,
            )
        (OUT / "logcat.txt").write_text(adb("logcat", "-d", "-t", "1800"))
        shot("failure")
        dump = adb("shell", "dumpsys", "input")
        (OUT / "input.txt").write_text(dump)
        subjects = ["FocusedWindow", "Unresponsive", "ANR", "com.buffer.grannylegacyrm"]
        print(
            "::notice title=Input windows::"
            + " | ".join(
                l.strip()[:350]
                for l in dump.splitlines()
                if any(k in l for k in subjects)
            )[:2000],
            flush=True,
        )
        print(
            "::notice title=Last screen taps::"
            + " | ".join(
                [l.strip() for l in dump.splitlines() if "MotionEvent(" in l][-5:]
            )[:1800],
            flush=True,
        )
        raise
    finally:
        if watch:
            watch.proc.terminate()
        adb("shell", "wm", "size", "reset")
