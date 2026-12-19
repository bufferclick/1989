"""Exercise the signed NativeActivity through real screen taps, Back, captured
pixels and OS lifecycle events. There is no automation API inside the APK.
"""

from io import BytesIO
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
from PIL import Image, ImageChops, ImageStat
from launch_timing import compare

PKG = "com.buffer.grannylegacyrm"
ACT = PKG + "/android.app.NativeActivity"
OUT = Path("device-ui")
OUT.mkdir(exist_ok=True)


def adb(*args):
    return subprocess.check_output(["adb", *map(str, args)], timeout=35).decode(
        errors="replace"
    )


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


def scenario(label, size, full, cutout=False):
    adb("shell", "am", "force-stop", PKG)
    adb("shell", "wm", "size", "reset" if cutout else size)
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
    m = wait(r"LegacyScene FirstPart \| surface=(\d+)x(\d+) cutout=\[(.*?)\]")
    time.sleep(0.6)
    m = wait(r"LegacyScene FirstPart \| surface=(\d+)x(\d+) cutout=\[(.*?)\]")
    # Do not steal emulator CPU with repeated screen captures while measuring pacing.
    dt = int(wait(r"LegacyIdle intervals=120 elapsed_ms=(\d+)", 25)[1])
    m = wait(r"LegacyScene FirstPart \| surface=(\d+)x(\d+) cutout=\[(.*?)\]")
    w, h = int(m[1]), int(m[2])
    insets = list(map(float, m[3].split(",")))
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
            round(top + y * s + (sh - 1080 * s) * b),
        )

    def tap(x, y, expected, a=0.5, b=0.5, state=""):
        print(f"tap {point(x, y, a, b)} -> {expected} {state}", flush=True)
        watch.mark()
        xy = point(x, y, a, b)
        adb("shell", "input", "tap", *xy)
        wait("LegacyScene " + re.escape(expected) + r" \|[^\n]*" + state)
        time.sleep(0.35)

    def back(expected):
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
    tap(391, 530, "SecondPart", 0, 0.5)
    shot(label + "-options")
    tap(1066, 391, "PartVisuals", 0, 0.5)
    tap(1710, 93, "Advanced", 1, 0)
    shot(label + "-advanced")
    back("PartVisuals")
    tap(1510, 874, "PartVisuals")
    back("SecondPart")
    tap(1683, 987, "LoadItUpPart", 1, 1)
    tap(963, 987, "Coming soon", 0.5, 1)
    shot(label + "-guard")
    back("LoadItUpPart")
    back("SecondPart")
    back("FirstPart")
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
        # Read the saved language back on a new Activity/process, not just from memory.
        adb("shell", "am", "force-stop", PKG)
        watch.mark()
        adb("shell", "am", "start", "-W", "-n", ACT)
        wait(r"LegacyScene FirstPart \|[^\n]*lang=ES flags=false")
        time.sleep(0.45)
        tap(100, 1016, "FirstPart", 0, 1, "flags=true")
        tap(145, 655, "FirstPart", 0, 1, "lang=EN flags=false")
        adb("shell", "input", "keyevent", 3)
        time.sleep(0.4)
        watch.mark()
        adb("shell", "am", "start", "-W", "-n", ACT)
        wait(r"LegacyScene FirstPart \|")
        tap(391, 530, "SecondPart", 0, 0.5)
    if cutout:
        adb("shell", "cmd", "overlay", "disable", match[0])


if __name__ == "__main__":
    try:
        # The Android first-run immersive tutorial is OS UI. A human can dismiss
        # it; automated coordinates must not be intercepted by that overlay.
        adb(
            "shell",
            "settings",
            "put",
            "secure",
            "immersive_mode_confirmations",
            "confirmed",
        )
        adb("shell", "svc", "power", "stayon", "true")
        adb("shell", "setprop", "debug.rustlegacy.input", "1")
        old = next(Path("baseline").glob("RustLegacy*.apk"), None)
        if old:
            compare(old, sys.argv[1], OUT)
        adb("install", "-r", sys.argv[1])
        watch = LiveLog()
        scenario("16x9", "540x960", True)
        scenario("wide-cutout", "480x1068", False, True)
    except Exception as e:
        print(
            "::error title=APK smoke test::" + str(e).replace("\n", " ")[:2200],
            flush=True,
        )
        (OUT / "logcat.txt").write_text(adb("logcat", "-d", "-t", "1800"))
        shot("failure")
        dump = adb("shell", "dumpsys", "input")
        (OUT / "input.txt").write_text(dump)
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
