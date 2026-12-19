"""Exercise the depth-rendered level in a signed APK through the digitizer, without
teleport/debug controls. Get position from diagnostics, verify frame pixels too.
"""

import math
import time

from handset_input import await_game_window, drag, finger
from PIL import ImageChops, ImageStat

RE = r"LegacyLevel feet=([-\d.]+),([-\d.]+),([-\d.]+) yaw=([-\d.]+) pitch=([-\d.]+) crouch=(true|false)"


def check(
    label, api, w, h, edges, lift, watch, wait, shot, back, tap, *, capture=False
):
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

    wait(r"LegacyLevel [^\n]*phase=Dawn day=1")
    if not capture:
        shot(label + "-day-one")
    tap_at(button(0.836, 0, 108))
    wait(r"LegacyLevel [^\n]*phase=Playing day=1")
    first = sample()
    assert abs(float(first[1]) - 13.75) < 0.07 and abs(float(first[3]) + 7.16) < 0.07, (
        first[0]
    )
    time.sleep(0.3)
    region = (int(w * 0.3), int(h * 0.2), int(w * 0.7), int(h * 0.73))
    if not capture:
        a = shot(label + "-bedroom").crop(region)
        assert sum(ImageStat.Stat(a).stddev) > 12, "No textured room visible in center"
    px, py = button(0.055, 0.93, 292)
    py -= round(292 * s * 0.29)
    turn = await_game_window((px, py, w, h))
    watch.mark()
    # End this single held contact as the player actually walks into reach, not
    # after N ms on a particular emulator (whose render speed is variable).
    finger(
        px,
        py,
        w,
        h,
        turn,
        while_down=lambda: wait(r"LegacyLevel feet=(?:9|10)\.\d+,", 16),
    )
    time.sleep(0.2)
    # A software Vulkan submission can outlive the UP request; read the first
    # presented position with the stick released, never an earlier mid-stride pose.
    moved = wait(RE + r"[^\n]*moving=false", 18)
    assert float(moved[1]) < float(first[1]) - 0.25, (first[0], moved[0])
    assert abs(float(moved[2]) - float(first[2])) < 0.7, "Walk fell through bedroom"
    # Aim at the recovered world-space vase on the table. Input is exclusively
    # via a digitizer drag; these are coordinates in the real level, not a tap hook.
    vx, vy, vz = (
        7.895 - float(moved[1]),
        22.73 - (float(moved[2]) + 3.71743),
        -9.927 - float(moved[3]),
    )
    dx = math.atan2(vx, vz) - float(moved[4])
    dy = math.atan2(vy, math.hypot(vx, vz)) - float(moved[5])
    start = (round(lx + lw * 0.58), round(ly + lh * 0.42))
    end = (round(start[0] + dx * lh / 2.5), round(start[1] - dy * lh / 2.5))
    turn = await_game_window((*start, w, h))
    watch.mark()
    drag(start, end, w, h, turn)
    # DOWN itself submits an unchanged scene. A slow software GPU may still
    # be displaying it when drag() returns. Wait for the real ray hit after
    # MOVE, not merely the latest pose at a wall-clock delay.
    turned = wait(RE + r"[^\n]*phase=Playing day=1 [^\n]*focus_id=46 ", 18)
    assert (
        abs(float(turned[4]) - float(first[4])) > 0.25 and abs(float(turned[5])) > 0.04
    ), turned[0]
    if not capture:
        unheld = shot(label + "-room-turned")
        b = unheld.crop(region)
        diff = sum(ImageStat.Stat(ImageChops.difference(a, b)).mean)
        assert diff > 5, ("look changed state but not geometry", diff)
    tap_at(button(0.965, 0.63, 152))
    wait(r"hand_id=46 ")
    if not capture:
        picked = shot(label + "-vase-picked")
        # Inspect the hand in the 3D scene, left of the right action column
        # and above Drop. A changed HUD label alone cannot satisfy this check.
        foreground = (
            round(w * 0.61),
            round(h * 0.43),
            round(w * 0.86),
            round(h * 0.77),
        )
        hist = (
            ImageChops.difference(
                picked.crop(foreground).convert("RGB"),
                unheld.crop(foreground).convert("RGB"),
            )
            .convert("L")
            .histogram()
        )
        hand_change = sum(hist[10:]) / sum(hist)
        assert hand_change > 0.025, (
            "picked vase is not visible in the foreground",
            hand_change,
        )

    tap_at(button(0.805, 0.92, 152))
    wait(r"hand_id=0 ")
    if capture:
        # The audible drop at the table is real. Wait for Granny to investigate
        # on the PC navmesh and capture the player; do not inject an enemy pose.
        wait(r"LegacyLevel [^\n]*phase=Caught day=1", 100)
        wait(r"LegacyLevel [^\n]*phase=Dawn day=2", 25)
        shot(label + "-day-two")
        tap_at(button(0.836, 0, 108))
        new = wait(RE + r"[^\n]*phase=Playing day=2", 20)
        assert abs(float(new[1]) - 13.75) < 0.1 and new[6] == "false", new[0]
        wait(r"LegacyLevel [^\n]*phase=Playing day=2 [^\n]*hand_id=0 ", 20)
        print(
            "::notice title=Signed capture::Dropped vase led to Granny capture; Day 2 respawned in the bedroom with empty hands.",
            flush=True,
        )
    else:
        tap_at(button(0.965, 0.98, 152))
        wait(RE.replace("(true|false)", "true"))
        back("HousePause")
        shot(label + "-house-paused")
        back("House")
        resumed = sample()
        assert (
            abs(float(resumed[1]) - float(moved[1])) < 0.1 and resumed[6] == "true"
        ), resumed[0]
    tap_at(button(0, 0, 108))
    wait(r"LegacyScene HousePause \|")
    tap(960, 648, "FirstPart")
    if capture:
        return
    print(
        f"::notice title=Playable bedroom::{label} {api}: original spawn → stick x {first[1]} to {moved[1]}, yaw {first[4]} to {turned[4]}, textured center change {diff:.1f}; visible vase changed {hand_change:.1%} of the foreground crop, pickup/drop, crouch and pause/resume retained state.",
        flush=True,
    )
