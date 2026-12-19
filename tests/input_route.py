"""Test-only: map a logical tap only when InputReader and InputDispatcher agree."""

import re

RECT = re.compile(r"\[(-?\d+),\s*(-?\d+)\]\[(-?\d+),\s*(-?\d+)\]")


def natural(x, y, w, h, turn):
    return (h - 1 - y, x) if turn == 1 else (y, w - 1 - x)


def contact_route(dump, owner, x, y, w, h):
    # The launcher is portrait. After resume the native landscape buffer and
    # keyboard focus can be ready *before* a touchable landscape window exists.
    if "DispatchFrozen: true" in dump or "DispatchEnabled: false" in dump:
        return None
    view = re.search(
        r"Viewport INTERNAL: displayId=0,[^\n]*?orientation=([13]), logicalFrame=\[0, 0, "
        + str(w)
        + ", "
        + str(h)
        + r"\][^\n]*?isActive=\[1\]",
        dump,
    )
    if not view:
        return None
    turn = int(view[1])
    px, py = natural(x, y, w, h, turn)
    # In this dump touchableRegion and raw digitizer points are in the same
    # (unrotated) display space. Windows are listed front-to-back. Input sinks
    # with no channel can still intercept touches during a launcher transition.
    for line in dump.splitlines():
        row = re.match(
            r"\s*\d+: name='([^']+)', id=-?\d+, displayId=0, inputConfig=([^,]+),", line
        )
        if not row or any(f in row[2] for f in ("NOT_VISIBLE", "NOT_TOUCHABLE", "SPY")):
            continue
        region = line.partition("touchableRegion=")[2].partition(", ownerPid=")[0]
        for l, t, r, b in RECT.findall(region):
            if int(l) <= px < int(r) and int(t) <= py < int(b):
                return (
                    turn
                    if row[1] == owner and "NO_INPUT_CHANNEL" not in row[2]
                    else None
                )
    return None
