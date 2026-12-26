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

MAIN = ("-a", "android.intent.action.MAIN", "-c")
HOME_INTENT = (*MAIN, "android.intent.category.HOME")
APP_INTENT = (*MAIN, "android.intent.category.LAUNCHER")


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


def resolve(*intent):
    result = (
        adb("shell", "cmd", "package", "resolve-activity", "--brief", *intent)
        .strip()
        .splitlines()[-1]
    )
    assert "/" in result, result
    return result


def park_on_launcher(package, home):
    # force-stop already leaves the app. A second HOME *key* can start Quickstep
    # while the next timed launch is happening, so that trial measures the
    # launcher instead of either APK. Establish a settled baseline before t=0.
    adb("shell", "am", "force-stop", package)
    adb("shell", "am", "start", "-W", *HOME_INTENT)
    end = time.monotonic() + 15
    since = None
    while time.monotonic() < end:
        if re.search(r"mCurrentFocus=[^;]*\b" + re.escape(home) + "/", focus()):
            if since is None:
                since = time.monotonic()
            elif time.monotonic() - since >= 0.75:
                return
        else:
            since = None
        time.sleep(0.2)
    raise AssertionError("Launcher did not settle before timed launch: " + focus())


def home_anr_owns_window(home, status):
    return bool(
        re.search(
            r"mCurrentFocus=[^;]*Application Not Responding: "
            + re.escape(home)
            + r"(?=[}\s;]|$)",
            status,
        )
    )


def clear_home_overlay(package, home, status):
    """Only when Android focused the launched app *behind* Home's ANR dialog."""
    if (
        package == home
        or not home_anr_owns_window(home, status)
        or not re.search(r"mFocusedApp=[^;]*\s" + re.escape(package) + r"/", status)
    ):
        return
    print(
        f"::warning title=Android system window::Stopping hung {home}; leaving the running game untouched.",
        flush=True,
    )
    adb("shell", "am", "force-stop", home)
    end = time.monotonic() + 12
    while time.monotonic() < end:
        if re.search(r"mCurrentFocus=[^;]*\s" + re.escape(package) + r"/", focus()):
            return
        time.sleep(0.2)
    raise AssertionError(f"Game did not regain focus after Home ANR: {focus()}")


def park_before_first_install_launch(package, home):
    """Room tests only, on a disposable AVD. Never retry the game launch."""
    try:
        park_on_launcher(package, home)
    except AssertionError:
        status = focus()
        # The package was just cleared and has never been launched in this
        # test. A Launcher ANR sometimes owns the fresh AVD's first window.
        # Recover ONLY that named system Home process, once. Any game ANR,
        # other window, or a second failure is still a test failure.
        if home == package or not home_anr_owns_window(home, status):
            raise
        print(
            f"::warning title=Android preflight::Restarting unresponsive Home before the single app launch: {home}",
            flush=True,
        )
        adb("shell", "am", "force-stop", home)
        park_on_launcher(package, home)


def capture():
    from PIL import Image

    raw = subprocess.check_output(["adb", "exec-out", "screencap"], timeout=15)
    w, h, fmt = struct.unpack_from("<III", raw)
    header = len(raw) - 4 * w * h
    if fmt in (1, 2) and header in (12, 16):
        return Image.frombytes("RGBA", (w, h), raw[header:]).convert("L")
    png = subprocess.check_output(["adb", "exec-out", "screencap", "-p"], timeout=15)
    return Image.open(BytesIO(png)).convert("L")


def targets():
    from PIL import Image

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
    from PIL import ImageStat

    package = "com.buffer.grannylegacyrm"
    adb("install", apk)
    try:
        activity = resolve(*APP_INTENT, package)
        assert activity.startswith(package + "/"), activity
        home = resolve(*HOME_INTENT).split("/", 1)[0]
        masks = list(targets())
        times = []
        for attempt in range(3):
            park_on_launcher(package, home)
            t = time.monotonic()
            adb("shell", "am", "start", *APP_INTENT, "-n", activity)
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
