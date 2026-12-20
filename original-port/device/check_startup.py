"""Launch and tap the original Unity APK on the disposable CI emulator only.

Retain just the two package-focused frames for visual review. Never dump the
log buffer, serial, window list, environment, accounts, or device settings.
"""

import io
import os
import re
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

PKG = "org.grannylegacy.portdiagnostic"


def adb(*args):
    return subprocess.check_output(["adb", "-e", *args], timeout=25)


def focus():
    windows = adb("shell", "dumpsys", "window", "windows")
    return bool(
        re.search(rb"mCurrentFocus=Window\{[^}\r\n]*\s" + PKG.encode() + rb"/", windows)
    )


def wait(label, fn, seconds=90):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        value = fn()
        if value:
            return value
        time.sleep(0.75)
    raise RuntimeError("Timeout at " + label + "; not a passing Android startup")


def frame(pid, dest):
    def verify_focus():
        if not focus() or adb("shell", "pidof", "-s", PKG).strip() != pid:
            raise RuntimeError("Unity game lost focus or restarted; no capture")

    verify_focus()
    data = adb("exec-out", "screencap", "-p")
    verify_focus()
    im = Image.open(io.BytesIO(data))
    im.load()
    if im.format != "PNG" or im.width <= im.height:
        raise ValueError("No landscape game frame")
    dest.write_bytes(data)
    # Ignore the possible development watermark/system bars: require visible
    # content away from the edges. These checks do not replace inspecting frames.
    view = (
        im.crop(
            (im.width // 10, im.height // 10, im.width * 9 // 10, im.height * 9 // 10)
        )
        .convert("L")
        .resize((160, 90))
    )
    if ImageStat.Stat(view).stddev[0] < 4 or sum(view.histogram()[24:]) < 100:
        raise ValueError("Blank or nearly flat " + dest.name)
    return im.size, view


def check(out):
    if (
        not os.environ.get("GITHUB_ACTIONS")
        or adb("shell", "getprop", "ro.kernel.qemu").strip() != b"1"
    ):
        raise RuntimeError("Use only a disposable Actions Android emulator")
    out.mkdir(exist_ok=False)
    component = (
        adb("shell", "cmd", "package", "resolve-activity", "--brief", PKG)
        .decode()
        .splitlines()[-1]
        .strip()
    )
    if not re.fullmatch(re.escape(PKG) + r"/[\w.$]+", component):
        raise ValueError("No original game launcher")
    # This AVD was freshly provisioned and only this verified APK installed.
    adb("shell", "am", "start", "-W", "-n", component)
    wait("game window focus", focus)
    pid = adb("shell", "pidof", "-s", PKG).strip()
    if not re.fullmatch(rb"\d+", pid):
        raise ValueError("No original Unity process")

    def marker(pattern):
        log = adb("logcat", "-d", "--pid=" + pid.decode(), "-s", "Unity:I", "*:S")
        if (
            b"BUFFERS_STARTUP HOUSE_NOT_READY" in log
            or b"BUFFERS_STARTUP MENU_NOT_HITTABLE" in log
        ):
            raise RuntimeError("Game reported an incomplete startup handoff")
        return re.search(rb"BUFFERS_STARTUP " + pattern + rb"\s*$", log, re.MULTILINE)

    menu = wait(
        "rendered and raycastable Play button",
        lambda: marker(rb"MENU (\d+) (\d+) (\d+) (\d+)"),
    )
    size, before = frame(pid, out / "menu.png")
    x, y, w, h = map(int, menu.groups())
    if (
        min(w, h) <= 0
        or not (0 <= x < w and 0 <= y < h)
        or abs((size[0] / size[1]) / (w / h) - 1) > 0.04
    ):
        raise ValueError("Unexpected game viewport; refusing to tap")
    if not focus():
        raise ValueError("Game lost focus before Play tap")
    adb(
        "shell",
        "input",
        "tap",
        str(round(x * size[0] / w)),
        str(round(y * size[1] / h)),
    )
    wait("Play tap received", lambda: marker(b"PLAY"), 10)
    wait("original house camera, player and mobile HUD", lambda: marker(b"HOUSE"), 120)
    _, after = frame(pid, out / "house.png")
    if ImageStat.Stat(ImageChops.difference(before, after)).mean[0] < 3:
        raise ValueError("The screen did not visibly transition from the menu")
    print(
        "Original Unity APK: focused nonblank title, real Android tap, house handoff and changed frame. Inspect menu.png and house.png; this is not a playthrough."
    )


if __name__ == "__main__":
    check(Path("startup-frames"))
