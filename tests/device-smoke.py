"""Exercise the release APK through Android accessibility (not a desktop mock)."""

from pathlib import Path
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

PACKAGE = "com.buffer.grannylegacyrm"


def adb(*args):
    return subprocess.check_output(["adb", *args], timeout=30).decode(errors="replace")


def find(label, tap=False):
    for _ in range(8):
        try:
            adb("shell", "uiautomator", "dump", "/sdcard/menu-ui.xml")
            xml = ET.fromstring(adb("exec-out", "cat", "/sdcard/menu-ui.xml"))
            for node in xml.iter("node"):
                if label in (node.get("text"), node.get("content-desc")):
                    if tap:
                        x, y, r, b = map(int, re.findall(r"\d+", node.attrib["bounds"]))
                        adb(
                            "shell",
                            "input",
                            "tap",
                            str((x + r) // 2),
                            str((y + b) // 2),
                        )
                    return
        except (ET.ParseError, subprocess.SubprocessError):
            pass
        time.sleep(0.4)
    tree = adb("exec-out", "cat", "/sdcard/menu-ui.xml")
    Path("device-ui.xml").write_text(tree)
    raise AssertionError(f"Android did not expose {label!r}: {tree[-1200:]}")


if __name__ == "__main__":
    try:
        adb("install", "-r", sys.argv[1])
        adb("shell", "am", "start", "-W", "-n", PACKAGE + "/.MainActivity")
        find("Play", True)
        find("Visuals", True)
        find("Colorblind", True)
        adb("shell", "input", "keyevent", "4")
        find("Continue", True)
        find("Continue", True)
        find("Coming soon")
        adb("shell", "input", "keyevent", "4")
        find("Continue")
        print(
            "Verified on Android: title → Options → Visuals → Options → Game Tips → Coming soon → Game Tips."
        )
    except Exception as exc:
        print("::error title=APK smoke test::" + str(exc).replace("\n", " ")[:1500])
        raise
