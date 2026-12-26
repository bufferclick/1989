"""On the signed APK, make noise with the vase and let Granny investigate.

Only use ordinary touch controls. The PC bed anchors and the rendered frame
observations let us distinguish hiding and leaving from remaining at spawn.
"""

import json
import math
import re
import sys
import time
import zipfile

from signed_book import OUT, STATE, Handset, fresh_install, state


def walk_until(d, dx, dz, reached):
    # These are zones, not a recorded path around solid walls. Release the
    # pad on entry instead of oscillating around one subpixel waypoint.
    with d.pad() as push:
        for _ in range(120):
            if reached(d.cur):
                break
            push(dx, dz)
        else:
            raise AssertionError(("did not enter bedroom approach", d.cur))
    assert reached(d.cur), ("released outside the approach", d.cur)


def in_bed_zone(q, zone, player):
    # Vertical capsule segment versus the PC oriented trigger, in world units.
    # The camera and outside-anchor assertions below independently check that
    # the signed game, not just this calculation, accepted both interactions.
    half = player["height"] / 2
    r = player["radius"]
    p = (q.x, q.y + half, q.z)
    dist_sq = 0.0
    for row, extent in zip(zone["inv"], zone["half"]):
        v = sum(a * b for a, b in zip(row, p)) + row[3]
        gap = max(0, abs(v) - extent - abs(row[1]) * (half - r))
        dist_sq += gap**2 / sum(a * a for a in row[:3])
    return dist_sq < (r - 0.01) ** 2


def play(d):
    d.start(preset=4, difficulty=1, granny=True)
    d.action("skip", 0)
    walk_until(d, -0.65, 0, lambda q: q.x < 10.5)
    d.focus(1356, [7.895, 22.73, -9.927])
    d.action("interact", 46)
    zone = min(
        (z for z in d.stage["zones"] if z["name"] == "Hide under bed"),
        key=lambda z: math.hypot(z["outside"][0] - d.cur.x, z["outside"][2] - d.cur.z),
    )
    walk_until(d, 0.6, 0, lambda q: in_bed_zone(q, zone, d.stage["player"]))
    here = (d.cur.x, d.cur.y, d.cur.z)
    assert d.point_at([here[0] - 10, here[1] + d.stage["player"]["eye"], here[2]])
    d.tap(
        *d.hud(0.805, 0.92, 152),
        r"LegacyLevel [^\n]*phase=Playing day=1 [^\n]*hand_id=0 ",
    )

    def secondary(heading):
        # The ordinary Secondary press must actually change the camera. A
        # frame with unchanged feet/empty hands alone doesn't prove hiding.
        rx = (
            r"LegacyLevel feet=[^ ]+ yaw="
            + re.escape(f"{heading:.4f}")
            + r" pitch=0\.0000 "
        )
        d.tap(*d.hud(0.805, 0.52, 152), rx)
        return state(d.log.wait(STATE, 10)[0])

    hidden = secondary(zone["camera"][3])
    assert math.dist(here, (hidden.x, hidden.y, hidden.z)) < 0.05, hidden
    d.snapshot("bed-hidden")
    d.tap(
        *d.hud(1, 0, 108), STATE
    )  # the clock requests fresh presented poses while still
    closest = math.inf
    arrived = False
    until = time.monotonic() + 200
    while time.monotonic() < until:
        d.log.mark()
        frame = d.log.wait(STATE, 12)[0]
        q = state(frame)
        assert (q.phase, q.day, q.hand) == ("Playing", 1, 0), q
        assert (
            abs(q.yaw - hidden.yaw) < 0.001 and math.dist(here, (q.x, q.y, q.z)) < 0.05
        ), q
        enemy = re.search(r"granny=([\d.-]+),([\d.-]+),([\d.-]+) ", frame)
        distance = math.dist(here, tuple(map(float, enemy.groups())))
        closest = min(distance, closest)
        if not arrived and distance < d.stage["granny"]["capture"]:
            arrived = True
            d.snapshot("bed-investigation")
        if arrived and distance**2 > d.stage["granny"]["range_sq"]:
            break
    else:
        raise AssertionError(("Granny did not approach and leave", closest, arrived))

    outside = zone["outside"]
    left = secondary(outside[3])
    assert (left.phase, left.day, left.hand) == ("Playing", 1, 0), left
    assert math.hypot(left.x - outside[0], left.z - outside[2]) < 0.02, left
    d.snapshot("bed-outside")
    print(
        f"::notice title=Signed bedroom hiding::Dropped the vase, hid, and stayed on Day 1 as Granny came within {closest:.2f} units and moved away ({distance:.2f}). Left at {left.x},{left.y},{left.z}.",
        flush=True,
    )


if __name__ == "__main__":
    apk, case = sys.argv[1:]
    assert case == "bed"
    with zipfile.ZipFile(apk) as f:
        stage = json.loads(f.read("assets/native/house/level.json"))
    fresh_install(apk)
    d = Handset(stage)
    try:
        play(d)
    except Exception as exc:
        print(
            "::error title=Signed bedroom hiding::"
            + str(exc).replace("\n", " ")[:1800],
            flush=True,
        )
        d.snapshot("bed-failed")
        raise
    finally:
        d.log.close()
        (OUT / "bed-walk.log").write_text("".join(d.log.lines))
