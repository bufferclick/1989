"""Optional same-device comparison: time from am start to seeing BOTH real PC
wordmarks on screen, not to seeing the Activity or its system splash. Three
process-cold launches per build. Sampling via adb adds measurement latency.
"""

from io import BytesIO
from pathlib import Path
import statistics, subprocess, time, struct
from PIL import Image, ImageStat


def adb(*args):
    return subprocess.check_output(["adb", *map(str, args)], timeout=30).decode(
        errors="replace"
    )


def measure(apk):
    package = "com.buffer.grannylegacyrm"
    adb("install", apk)
    try:
        activity = (
            adb("shell", "cmd", "package", "resolve-activity", "--brief", package)
            .strip()
            .splitlines()[-1]
        )
        assert activity.startswith(package + "/"), activity
        targets = []
        for name, rect in [
            ("GrannyText", (560, 40, 910, 190)),
            ("PlayButton1", (126, 242, 265, 288)),
        ]:
            art = (
                Image.open(Path("art/pc") / (name + ".webp"))
                .resize((rect[2] - rect[0], rect[3] - rect[1]))
                .getchannel("A")
            )
            targets.append(
                (
                    rect,
                    art.point(lambda v: 255 if v > 175 else 0),
                    art.point(lambda v: 255 if v < 30 else 0),
                )
            )
        times = []
        for _ in range(3):
            adb("shell", "am", "force-stop", package)
            adb("shell", "input", "keyevent", 3)
            time.sleep(0.55)
            t = time.monotonic()
            adb("shell", "am", "start", "-n", activity)
            while time.monotonic() - t < 15:
                # Read the virtual display without PNG encoding on the measured device.
                raw = subprocess.check_output(
                    ["adb", "exec-out", "screencap"], timeout=12
                )
                w, h, fmt = struct.unpack_from("<III", raw)
                header = len(raw) - 4 * w * h
                if fmt in (1, 2) and header in (12, 16):
                    screen = Image.frombytes("RGBA", (w, h), raw[header:]).convert("L")
                else:
                    screen = Image.open(
                        BytesIO(
                            subprocess.check_output(
                                ["adb", "exec-out", "screencap", "-p"], timeout=12
                            )
                        )
                    ).convert("L")
                if screen.size != (960, 540):
                    continue

                def contrast(target):
                    rect, pos, neg = target
                    tile = screen.crop(rect)
                    return (
                        ImageStat.Stat(tile, pos).mean[0]
                        - ImageStat.Stat(tile, neg).mean[0]
                    )

                if all(contrast(x) > 85 for x in targets):
                    times.append(round((time.monotonic() - t) * 1000))
                    break
            else:
                raise AssertionError(f"No visible PC title for {apk}")
        return times
    finally:
        adb("uninstall", package)


def compare(old, new, out):
    adb("shell", "wm", "size", "540x960")
    baseline = measure(old)
    native = measure(new)
    line = f"Process-cold launch to visible Play + title (adb pixels, median of 3, same API 34 emulator): {Path(old).name} {statistics.median(baseline)} ms {baseline}; {Path(new).name} {statistics.median(native)} ms {native}."
    print("::notice title=Title startup comparison::" + line, flush=True)
    (out / "startup-comparison.txt").write_text(line + "\n")
