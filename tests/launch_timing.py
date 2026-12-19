"""Compare two same-emulator, process-cold launches by detecting the PC Play
wordmark AND the title in presented pixels. This includes adb sampling latency;
it does not use Activity-start or a log message as a proxy for visible content.
"""

import re
import statistics
import struct
import subprocess
import time
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageStat


def adb(*args):
    return subprocess.check_output(["adb", *map(str, args)], timeout=35).decode(
        errors="replace"
    )


def awake():
    adb("shell", "input", "keyevent", "KEYCODE_WAKEUP")
    adb("shell", "wm", "dismiss-keyguard")
    # Do not let an OS tutorial (or the screen timeout) intercept handset tests.
    adb(
        "shell",
        "settings",
        "put",
        "secure",
        "immersive_mode_confirmations",
        "confirmed",
    )
    adb("shell", "svc", "power", "stayon", "true")


def focus():
    text = adb("shell", "dumpsys", "window", "displays")
    return "; ".join(re.findall(r"m(?:CurrentFocus|FocusedApp)=[^\n]*", text)[:2])


def capture():
    raw = subprocess.check_output(["adb", "exec-out", "screencap"], timeout=15)
    w, h, fmt = struct.unpack_from("<III", raw)
    header = len(raw) - 4 * w * h
    if fmt in (1, 2) and header in (12, 16):
        return Image.frombytes("RGBA", (w, h), raw[header:]).convert("L")
    png = subprocess.check_output(["adb", "exec-out", "screencap", "-p"], timeout=15)
    return Image.open(BytesIO(png)).convert("L")


def targets():
    for name, rect in [
        ("GrannyText", (560, 40, 910, 190)),
        ("PlayButton1", (126, 242, 265, 288)),
    ]:
        art = (
            Image.open(Path("art/pc") / (name + ".webp"))
            .resize((rect[2] - rect[0], rect[3] - rect[1]))
            .getchannel("A")
        )
        yield (
            rect,
            art.point(lambda v: 255 if v > 175 else 0),
            art.point(lambda v: 255 if v < 30 else 0),
        )


def measure(apk, out):
    package = "com.buffer.grannylegacyrm"
    adb("install", apk)
    try:
        activity = (
            adb("shell", "cmd", "package", "resolve-activity", "--brief", package)
            .strip()
            .splitlines()[-1]
        )
        assert activity.startswith(package + "/"), activity
        masks = list(targets())
        times = []
        for attempt in range(3):
            adb("shell", "am", "force-stop", package)
            adb("shell", "input", "keyevent", "KEYCODE_HOME")
            time.sleep(0.55)
            t = time.monotonic()
            adb("shell", "am", "start", "-n", activity)
            scores = []
            # A freshly installed baseline has to initialize Android System
            # WebView. Do not censor its slow launches or discard the first run.
            while time.monotonic() - t < 60:
                screen = capture()
                if screen.size == (960, 540):
                    scores = []
                    for rect, ink, outside in masks:
                        tile = screen.crop(rect)
                        scores.append(
                            ImageStat.Stat(tile, ink).mean[0]
                            - ImageStat.Stat(tile, outside).mean[0]
                        )
                    if min(scores) > 85:
                        times.append(round((time.monotonic() - t) * 1000))
                        print(
                            f"{Path(apk).name} visible launch {attempt + 1}: {times[-1]} ms",
                            flush=True,
                        )
                        break
                time.sleep(
                    0.18
                )  # avoid continuously encoding/copying the emulator screen
            else:
                screen.save(out / f"{Path(apk).stem}-launch-{attempt + 1}.png")
                raise AssertionError(
                    f"No visible Play + title: {apk}, attempt {attempt + 1}, screen={screen.size}, contrasts={scores}, {focus()}"
                )
        return times
    finally:
        adb("uninstall", package)


def compare(old, new, out):
    adb("shell", "wm", "size", "540x960")
    baseline = measure(old, out)
    native = measure(new, out)
    line = f"Process-cold launch to visible Play + title (adb pixels, median of 3, same API 34 emulator): {Path(old).name} {statistics.median(baseline)} ms {baseline}; {Path(new).name} {statistics.median(native)} ms {native}."
    print("::notice title=Title startup comparison::" + line, flush=True)
    (out / "startup-comparison.txt").write_text(line + "\n")
