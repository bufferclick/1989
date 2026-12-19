"""Phone input for the disposable API 34 AVDs (natural portrait panels).
Do not inject a second tap to make a failed action pass. During transitions the
launcher can cover a still-rendering game with its Recents input consumer; wait
for OS ownership *before* pressing, just as we wait for a presented scene.
"""

import re
import time

from launch_timing import adb

PKG = "com.buffer.grannylegacyrm"


def await_game_window():
    deadline = time.monotonic() + 12
    stable = 0
    while time.monotonic() < deadline:
        state = adb("shell", "dumpsys", "input")
        owner = re.search(r"FocusedWindows:\s*displayId=0, name='([^']+)'", state)
        consumers = [
            l
            for l in state.splitlines()
            if "name='recents_animation_input_consumer'" in l and "inputConfig=" in l
        ]
        recents = any(
            not any(
                flag in line
                for flag in ("NOT_VISIBLE", "NOT_TOUCHABLE", "NO_INPUT_CHANNEL")
            )
            for line in consumers
        )
        if owner and PKG in owner[1] and not recents:
            stable += 1
            if stable == 2:
                return
        else:
            stable = 0
        time.sleep(0.12)
    raise AssertionError(
        f"Android did not return touch ownership to the game (focus={owner[1] if owner else None}; Recents={recents})"
    )


def rotation():
    text = adb("shell", "dumpsys", "window", "displays")
    m = re.search(r"\bmRotation=(?:ROTATION_)?(\d+)\b", text)
    assert m and m[1] in ("1", "3", "90", "270"), "Expected sensor-landscape AVD"
    return 1 if m[1] in ("1", "90") else 3


def finger(x, y, w, h, turn, while_down=None):
    # The emulator console accepts physical panel pixels. Android rotates the
    # digitizer with the display; leave injection, hit testing and Back to the OS.
    assert 0 <= x < w and 0 <= y < h, (x, y, w, h)
    px, py = (h - 1 - y, x) if turn == 1 else (y, w - 1 - x)

    def contact(pressed):
        result = adb("emu", "event", "mouse", px, py, 0, pressed)
        assert "OK" in result, result

    contact(1)
    try:
        if while_down:
            while_down()
        else:
            time.sleep(0.08)
    finally:
        contact(0)
