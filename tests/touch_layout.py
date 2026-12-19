"""Physical edit → saved full-screen controls → pause → process restart.
No layout file or game state is modified via adb.
"""

import re
import time

from handset_input import PKG, await_game_window, drag, finger
from launch_timing import adb
from multitouch import Fingers
from PIL import ImageChops, ImageStat


def check(label, api, w, h, insets, lift, watch, wait, shot):
    left, top, right, bottom = insets
    sw, sh = w - left - right, h - top - bottom
    s = min(sw / 1920, sh / 1080)
    fx = left + 48 * s
    fw = sw - 96 * s
    fy = h - bottom - max(lift + 14 * s, 32 * s) - 84 * s
    by = top + 153 * s
    bh = fy - by - 32 * s
    rail = left + sw - 48 * s - 430 * s
    bw = rail - fx - 32 * s
    lw, lh = sw - 48 * s, sh - 24 * s - max(24 * s, lift + 14 * s)
    k = min((bw - 52 * s) / lw, (bh - 135 * s) / lh)
    ex = fx + bw / 2
    ey = by + 70 * s + (bh - 135 * s) / 2
    lx = left + 24 * s
    ly = top + 24 * s
    canvas = (ex - lw * k / 2, ey - lh * k / 2)
    center = (lx + lw / 2, ly + lh / 2)
    pad = 292 * s
    old = (lx + (lw - pad) * 0.055 + pad / 2, ly + (lh - pad) * 0.93 + pad / 2)
    old_editor = (canvas[0] + (old[0] - lx) * k, canvas[1] + (old[1] - ly) * k)
    region = tuple(map(round, (*canvas, canvas[0] + lw * k, canvas[1] + lh * k)))

    def name(stage):
        return f"{label}-controls-{stage}"

    def tap(xy, rx, held=False):
        x, y = map(round, xy)
        turn = await_game_window((x, y, w, h))
        watch.mark()
        finger(x, y, w, h, turn, while_down=(lambda: wait(rx)) if held else None)
        if not held:
            wait(rx)

    def opened():
        tap((left + 365 * s, top + 240 * s), r"LegacyLayout selected=move ")

    def saved():
        match = wait(
            r"LegacyLayout selected=move x=([\d.]+) y=([\d.]+) size=165 opacity=10"
        )
        assert max(abs(float(match[i]) - 0.5) for i in (1, 2)) < 0.025, match[0]

    opened()
    time.sleep(0.25)
    first = shot(name("default")).crop(region)
    x, y = map(round, old_editor)
    turn = await_game_window((x, y, w, h))
    watch.mark()
    drag((x, y), (ex, ey), w, h, turn)
    tap(
        (rail + 400 * s, by + bh * 0.46 + 88 * s),
        r"LegacyLayout selected=move [^\n]*size=165",
    )
    tap(
        (rail + 29 * s, by + bh * 0.72 + 88 * s),
        r"LegacyLayout selected=move [^\n]*opacity=10",
    )
    saved()
    time.sleep(0.25)
    edited = shot(name("edited")).crop(region)
    assert sum(ImageStat.Stat(ImageChops.difference(first, edited)).mean) > 0.6, (
        "HUD pixels did not change during edit"
    )
    tap((fx + fw - 185 * s, fy + 42 * s), r"LegacyScene ControlTest \|[^\n]*api=" + api)
    tap(old, r"LegacyControl input=Swipe to look", True)  # no stale movement hit box
    tap(
        center, r"LegacyControl input=Move", True
    )  # relocated pad on the actual full-size layout

    def button_at(rx, ry, side):
        return (
            lx + (lw - side * s) * rx + side * s / 2,
            ly + (lh - side * s) * ry + side * s / 2,
        )

    # The action groups in the PC bindings (including waking skip and game info).
    for action, rx, ry, side in [
        ("Interact", 0.965, 0.63, 152),
        ("Secondary", 0.805, 0.52, 152),
        ("Use item", 0.965, 0.34, 152),
        ("Drop", 0.805, 0.92, 152),
        ("Crouch", 0.965, 0.98, 152),
        ("Game info", 0.918, 0, 108),
        ("Skip intro", 0.836, 0, 108),
        ("Timer", 1, 0, 108),
    ]:
        tap(
            button_at(rx, ry, side),
            "LegacyControl input=" + re.escape(action) + " ",
            True,
        )
    if label == "16x9":
        stick = (center[0] + pad * 1.65 * 0.23, center[1])
        turn = await_game_window((*map(round, stick), w, h))
        contacts = Fingers(adb, w, h, turn)
        try:
            watch.mark()
            contacts.event(0, stick, True)
            wait(r"walking=true using=false")
            watch.mark()
            contacts.event(1, (lx + lw * 0.28, ly + lh * 0.46), True)
            wait(r"input=Swipe to look walking=true")
            watch.mark()
            contacts.event(2, button_at(0.965, 0.34, 152), True)
            wait(r"input=Use item walking=true using=true")
            watch.mark()
            contacts.event(1, (lx + lw * 0.35, ly + lh * 0.46))
            sample = wait(r"walking=true using=true aim=([\d.]+),[\d.]+ stick=([\d.]+)")
            assert float(sample[1]) > 0.54 and float(sample[2]) > 0.5, sample[0]
            shot(name("three-fingers"))
            # Release a nonzero pointer index. Walking must survive, looking must still work.
            watch.mark()
            contacts.event(2)
            wait(r"walking=true using=false")
            watch.mark()
            contacts.event(1, (lx + lw * 0.26, ly + lh * 0.46))
            sample = wait(r"walking=true using=false aim=([\d.]+),")
            assert float(sample[1]) < 0.5, sample[0]
            watch.mark()
            contacts.event(0)
            wait(r"walking=false using=false [^\n]*stick=0.00,0.00")
        finally:
            for slot in (2, 1, 0):
                contacts.event(slot)
        print(
            "::notice title=Simultaneous controls::Three independent digitizer slots: moving stick, swipe/aim and Use held together, non-primary release retained the other owners.",
            flush=True,
        )
    shot(name("saved-test"))
    tap((lx + 54 * s, ly + 54 * s), r"LegacyScene FirstPart \|", True)
    adb("shell", "am", "force-stop", PKG)
    watch.mark()
    adb("shell", "am", "start", "-W", "-n", PKG + "/android.app.NativeActivity")
    wait(rf"LegacyScene FirstPart \| surface={w}x{h} cutout=" + re.escape(str(insets)))
    opened()
    saved()
    time.sleep(0.25)
    again = shot(name("restarted")).crop(region)
    assert sum(ImageStat.Stat(ImageChops.difference(edited, again)).mean) < 1.5, (
        "saved board changed across restart"
    )
    tap(
        (fx + 120 * s, fy + 42 * s),
        r"LegacyLayout selected=move [^\n]*size=100 opacity=78",
    )
    tap((fx + 377 * s, fy + 42 * s), r"LegacyScene FirstPart \|")
    opened()
    saved()  # cancelled reset did not write
    tap(
        (fx + 120 * s, fy + 42 * s),
        r"LegacyLayout selected=move [^\n]*size=100 opacity=78",
    )
    tap((fx + fw - 493 * s, fy + 42 * s), r"LegacyScene FirstPart \|")
    print(
        f"::notice title=Signed touch layout::{label} ({api}): dragged Move to center, set 165% / 10%, tested old/new hit regions, top-left Pause, relaunch persistence and Cancel/Save.",
        flush=True,
    )
