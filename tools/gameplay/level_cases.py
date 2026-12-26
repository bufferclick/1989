"""Exercise declared PC front-door and day-plan ABIs off-device. The resulting
small decision tables are regression fixtures, not replacement Windows code.
"""

import ctypes as ct
import json
import sys
from pathlib import Path


class Setup(ct.Structure):
    _fields_ = [("target", ct.c_int32), ("enabled", ct.c_int32), ("value", ct.c_float)]


def collect(dll, out):
    lib = ct.CDLL(str(dll.resolve()))
    i = ct.c_int32
    u = ct.c_uint32
    f = ct.c_float

    def bind(name, ret, args):
        fn = getattr(lib, "granny_" + name + "_v1")
        fn.argtypes = args
        fn.restype = ret
        return fn

    mode = bind("puzzle_door_mode", i, [i, i, i])
    ready = bind("puzzle_door_ready", i, [i, f, u])
    setup = bind("days_setup_action", Setup, [i, i, i, u])
    plan = bind("days_enemy_plan", i, [i, i, i, i, i])
    masks = []
    plans = {}
    for m in range(4):
        answers = [mask for mask in range(64) if ready(m, 2.0, mask) == 1]
        minimum = min(answers, key=int.bit_count)
        assert answers == [v for v in range(64) if v & minimum == minimum] and all(
            ready(m, float(h), 63) == 0 for h in (0, 1, 3)
        )
        masks.append(minimum)
    for extra in range(2):
        for ver in range(9):
            for diff in range(6):
                actions = []
                for idx in range(80):
                    a = setup(extra, ver, diff, idx)
                    if not a.target:
                        break
                    assert 0 < a.target <= 28
                    actions.append([a.target, a.enabled, a.value])
                else:
                    raise ValueError("Missing day setup delimiter")
                plans[f"{extra}/{ver}/{diff}"] = {
                    "mode": mode(extra, ver, diff),
                    "actions": actions,
                }
    (out / "pc-level-cases.json").write_text(
        json.dumps(
            {
                "required_lock_bits": masks,
                "profiles": plans,
                "granny_spawn": [
                    [
                        [[plan(0, 1, d, g, p) for p in range(3)] for g in range(2)]
                        for d in range(6)
                    ]
                ],
            },
            separators=(",", ":"),
        )
        + "\n"
    )
    print(
        f"::notice title=PC door gates::{masks}; captured {len(plans)} version / difficulty / extra-lock setup sequences."
    )


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:3]))
