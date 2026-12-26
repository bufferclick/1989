"""Child of the staged_pixel_pad_* host tests; no adb or APK involved.

Exercise the device fixture on the real Rust level with one integer-pixel
pointer. The game supplies observations and accepts contacts/ordinary ticks.
Each walk must reach its stated outcome from spawn at different update intervals.
"""

import json
import os
import random
import sys
from pathlib import Path
from types import SimpleNamespace

from walk_geometry import BUTTONS, PATCH, look_drag, pad_pixel
from walk_pad import follow


def play(cadence, fixture):
    stage = json.loads((Path(os.environ["PC_STAGE"]) / "level.json").read_text())
    path = Path(__file__).with_name(fixture)
    rng = random.Random(43)
    q = SimpleNamespace(**json.loads(input()))

    def send(contacts=(), ticks=0):
        nonlocal q
        print(json.dumps({"contacts": contacts, "ticks": ticks}), flush=True)
        q = SimpleNamespace(**json.loads(input()))

    def aim(point, go):
        for offset in PATCH if go else [(0.0, 0.0)]:
            for _ in range(15):
                if go and go == q.target:
                    return
                eye = stage["player"]["crouch_eye" if q.crouch else "eye"]
                start, end = look_drag(q, point, eye, offset, 960, 540, 489)
                if start == end:
                    if not go:
                        return
                    break
                send([("down", *start), ("move", *end), ("up", *end)])
        raise AssertionError(("aim", go, point, q))

    def centre(rx, ry, size):
        side = size * 0.5
        return (12 + rx * (936 - side) + side / 2, 12 + ry * (489 - side) + side / 2)

    cx, cy = centre(0.055, 0.93, 292)
    finger = round(cx), round(cy)

    def push(dx, dz):
        nonlocal finger
        finger = pad_pixel(cx, cy, 52.56, q.yaw, dx, dz)
        ticks = rng.randint(2, 8) if cadence == "varied" else int(cadence)
        send([("move", *finger)], ticks)

    for j, line in enumerate(path.read_text().splitlines(), 1):
        row = json.loads(line)
        via = row.get("via")
        if via:
            send([("down", round(cx), round(cy))])
            follow(via, lambda: q, push)
            send([("up", *finger)])
            assert abs(q.y - via[-1][1]) < 0.75, (j, "floor", q, via[-1])
        if "aim" in row:
            aim(row["aim"], row.get("go"))
        pt = tuple(round(i) for i in centre(*BUTTONS[row["tap"]]))
        if row.get("sight"):
            assert q.loaded, (j, q)
        send([("down", *pt), ("up", *pt)])
        assert (q.grip, q.locks, q.crouch) == (
            row["grip"],
            row["locks"],
            row["crouch"],
        ), (j, row.get("go"), q)
        if row.get("sight"):
            assert not q.loaded, (j, q)
        send(ticks=round(row.get("wait", 0) * 60) + 4)
    assert q.phase == ("Escaped" if row.get("exit") else "Playing"), q


if __name__ == "__main__":
    play(*sys.argv[1:])
