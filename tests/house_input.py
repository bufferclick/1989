"""Exercise the depth-rendered level in a signed APK through the digitizer, without
teleport/debug controls. Get position from diagnostics, verify frame pixels too.
"""

import time

from handset_input import await_game_window, drag, finger
from PIL import ImageChops, ImageStat

RE = r"LegacyLevel feet=([-\d.]+),([-\d.]+),([-\d.]+) yaw=([-\d.]+) pitch=([-\d.]+) crouch=(true|false)"


def check(label, api, w, h, edges, lift, watch, wait, shot, back, tap):
    x, y, right, bottom = edges
    sw, sh = w - x - right, h - y - bottom
    s = min(sw / 1920, sh / 1080)
    lx, ly = x + 24 * s, y + 24 * s
    lw, lh = sw - 48 * s, sh - 24 * s - max(24 * s, lift + 14 * s)

    def button(rx, ry, sz):
        return (
            round(lx + (lw - sz * s) * rx + sz * s / 2),
            round(ly + (lh - sz * s) * ry + sz * s / 2),
        )

    def tap_at(pos):
        turn = await_game_window((*pos, w, h))
        watch.mark()
        finger(*pos, w, h, turn)

    def sample():
        return wait(RE, 22)

    first = sample()
    assert abs(float(first[1]) - 13.75) < 0.07 and abs(float(first[3]) + 7.16) < 0.07, (
        first[0]
    )
    time.sleep(0.3)
    region = (int(w * 0.3), int(h * 0.2), int(w * 0.7), int(h * 0.73))
    a = shot(label + "-bedroom").crop(region)
    assert sum(ImageStat.Stat(a).stddev) > 12, "No textured room visible in center"
    px, py = button(0.055, 0.93, 292)
    py -= round(292 * s * 0.29)
    turn = await_game_window((px, py, w, h))
    watch.mark()
    finger(px, py, w, h, turn, while_down=lambda: time.sleep(0.7))
    time.sleep(0.2)
    moved = sample()
    assert float(moved[1]) < float(first[1]) - 0.25, (first[0], moved[0])
    assert abs(float(moved[2]) - float(first[2])) < 0.7, "Walk fell through bedroom"
    start = (round(lx + lw * 0.42), round(ly + lh * 0.48))
    end = (round(lx + lw * 0.64), round(ly + lh * 0.57))
    turn = await_game_window((*start, w, h))
    watch.mark()
    drag(start, end, w, h, turn)
    time.sleep(0.3)
    turned = sample()
    assert (
        abs(float(turned[4]) - float(first[4])) > 0.25 and abs(float(turned[5])) > 0.04
    ), turned[0]
    b = shot(label + "-room-turned").crop(region)
    diff = sum(ImageStat.Stat(ImageChops.difference(a, b)).mean)
    assert diff > 5, ("look changed state but not geometry", diff)
    tap_at(button(0.965, 0.98, 152))
    wait(RE.replace("(true|false)", "true"))
    back("HousePause")
    shot(label + "-house-paused")
    back("House")
    resumed = sample()
    assert abs(float(resumed[1]) - float(moved[1])) < 0.25 and resumed[6] == "true", (
        resumed[0]
    )
    tap_at(button(0, 0, 108))
    wait(r"LegacyScene HousePause \|")
    tap(960, 648, "FirstPart")
    print(
        f"::notice title=Playable bedroom::{label} {api}: original spawn → stick x {first[1]} to {moved[1]}, yaw {first[4]} to {turned[4]}, textured center change {diff:.1f}; crouch, pause and resume retained state.",
        flush=True,
    )
