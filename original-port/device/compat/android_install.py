"""Check installation and launcher on an ephemeral x86_64/ARM-bridge AVD.

Record (but never turn into an A56 success claim) how far the guest gets on
this non-ARM kernel. The distinct Windows job tests original Play -> options.
"""

import os
import re
import subprocess
import time
import xml.etree.ElementTree as ET

PKG = "org.grannypc"
COMPONENT = PKG + "/com.winlator.legacy.GameActivity"


def adb(*args, timeout=35):
    return (
        subprocess.check_output(["adb", "-e", *args], timeout=timeout)
        .decode(errors="replace")
        .strip()
    )


def focus():
    return re.search(
        r"mCurrentFocus=Window\{[^}\n]* " + PKG + r"/",
        adb("shell", "dumpsys", "window"),
    )


def ui():
    adb("shell", "uiautomator", "dump", "/sdcard/a56-smoke.xml")
    return ET.fromstring(adb("shell", "cat", "/sdcard/a56-smoke.xml"))


def tap(element):
    x1, y1, x2, y2 = map(
        int,
        re.fullmatch(
            r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", element.attrib["bounds"]
        ).groups(),
    )
    adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))


def run():
    if (
        os.environ.get("GITHUB_ACTIONS") != "true"
        or adb("shell", "getprop", "ro.kernel.qemu") != "1"
    ):
        raise RuntimeError("Disposable Actions AVD only")
    abi = adb("shell", "getprop", "ro.product.cpu.abilist").split(",")
    if "arm64-v8a" not in abi:
        raise RuntimeError("This AVD doesn't advertise ARM64 APK installation support")
    adb("install", "Granny-Legacy-A56.apk", timeout=200)
    launcher = adb(
        "shell", "cmd", "package", "resolve-activity", "--brief", PKG
    ).splitlines()[-1]
    if launcher.strip() != COMPONENT:
        raise RuntimeError("Wrong installed launcher")
    adb("shell", "am", "start", "-W", "-n", COMPONENT)
    screen = ui()
    # On some AVD revisions Android presents the old-target notice before the
    # launcher. Only acknowledge that specific system dialog, no permissions.
    if any(
        "older version of Android" in n.get("text", "") for n in screen.iter("node")
    ):
        ack = screen.find(
            ".//node[@package='android'][@resource-id='android:id/button1']"
        )
        if ack is not None:
            tap(ack)
            screen = ui()
    start = next(
        (
            n
            for n in screen.iter("node")
            if n.get("package") == PKG and n.get("text", "").lower() == "start game"
        ),
        None,
    )
    if (
        not focus()
        or start is None
        or start.get("enabled") != "true"
        or screen.find(".//node[@text='Balanced 60']") is None
    ):
        raise RuntimeError("The installed APK did not present its game launcher")
    print(
        "::notice title=Android install::Release APK installed; Android resolved and displayed its own launcher with Balanced 60 and Start game. x86_64 AVD, not a Galaxy A56.",
        flush=True,
    )
    pid = adb("shell", "pidof", "-s", PKG)
    if not pid.isdecimal():
        raise RuntimeError("No launcher process")
    tap(start)
    deadline = time.monotonic() + 150
    while time.monotonic() < deadline:
        log = adb(
            "logcat",
            "-d",
            "--pid=" + pid,
            "-s",
            "LegacySetup:I",
            "LegacyGuest:E",
            "AndroidRuntime:E",
            "*:S",
        )
        if "FATAL EXCEPTION" in log:
            msg = next(
                (
                    s.split("AndroidRuntime:", 1)[-1]
                    for s in log.splitlines()
                    if "Caused by:" in s
                ),
                "check the app crash log",
            )
            raise RuntimeError("App crashed on test AVD: " + msg[:230])
        if "Game setup failed" in log:
            if (
                "x86_64" in abi
                and "GameSetup.checkTranslator" in log
                and (
                    "Exec format error" in log
                    or "could not run the bundled Box64 translator" in log
                )
            ):
                print(
                    "::warning title=Emulator guest limit::The Android launcher started setup, but this x86_64 AVD could not execute the ARM64 Box64 process. No Windows gameplay verified on Android.",
                    flush=True,
                )
                return
            reasons = [
                s.split("LegacySetup:", 1)[-1].strip()
                for s in log.splitlines()
                if re.search(r"(?:Exception|Error): ", s)
            ]
            raise RuntimeError(
                "App setup failed on test AVD: " + " ".join(reasons[:2])[:350]
            )
        if "Verified player and prefix; starting Windows executable" in log:
            print(
                "::notice title=Android handoff::Guest preflight, 41-file install, private Wine profile and game handoff succeeded on the emulator; not a rendered-game or FPS result.",
                flush=True,
            )
            return
        if adb("shell", "pidof", "-s", PKG) != pid:
            raise RuntimeError("Launcher process exited before the guest handoff")
        time.sleep(2)
    raise RuntimeError("Game setup timed out on the software emulator")


if __name__ == "__main__":
    try:
        run()
    except Exception as e:
        print(
            "::error title=Android install/launcher::"
            + str(e)[:700].replace("%", "%25").replace("\n", " ").replace("\r", " "),
            flush=True,
        )
        raise
