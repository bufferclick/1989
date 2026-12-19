"""Phone input for the disposable API 34 AVDs (natural portrait panels).
Do not inject a second tap to make a failed action pass. During transitions the
launcher can cover a still-rendering game with its Recents input consumer; wait
for OS ownership *before* pressing, just as we wait for a presented scene.
"""

import re
import time

from input_route import contact_route, natural
from launch_timing import adb

PKG = "com.buffer.grannylegacyrm"


def await_game_window(target=None, settle=0.12):
    deadline = time.monotonic() + 12
    since = None
    previous = None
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
        route = (
            (contact_route(state, owner[1], *target) if target else 0)
            if owner and PKG in owner[1] and not recents
            else None
        )
        if route is None or route != previous:
            since = None
        previous = route
        if route is not None:
            if since is None:
                since = time.monotonic()
            elif time.monotonic() - since >= settle:
                return route
        time.sleep(0.12)
    raise AssertionError(
        f"Android did not return touch ownership to the game (focus={owner[1] if owner else None}; Recents={recents}; target={target}; route={previous})"
    )


def finger(x, y, w, h, turn, while_down=None):
    # The emulator console accepts physical panel pixels. Android rotates the
    # digitizer with the display; leave injection, hit testing and Back to the OS.
    assert 0 <= x < w and 0 <= y < h, (x, y, w, h)
    px, py = natural(x, y, w, h, turn)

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


def drag(start, finish, w, h, turn):
    """One contact held from start through MOVE samples; no second tap."""

    def event(x, y, down):
        px, py = natural(round(x), round(y), w, h, turn)
        assert "OK" in adb("emu", "event", "mouse", px, py, 0, down)

    x, y = start
    event(x, y, 1)
    try:
        for i in range(1, 6):
            time.sleep(0.045)
            event(x + (finish[0] - x) * i / 5, y + (finish[1] - y) * i / 5, 1)
    finally:
        event(*finish, 0)
