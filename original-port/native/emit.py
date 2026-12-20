"""Build the input/inventory slice from the original decompiled C, not from a truth table.

Internal inferred types belong to the decompiler. The exported integer ABI is
from the corresponding v1.0.3 managed extern declarations. Never stub an export.
"""

import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path

REF = Path(__file__).resolve().parents[2] / "docs/pc-reference/gameplay"
SOURCE = "plugin-bodies.c.gz"
DIGEST = "64b4f581811f2e125644b3ab115573d31efc3679f45c29a468d02b70ebdde9ad"
ABI = {
    "granny_inventory_pickup_v1": ("Inventory.PlanPickup", 2),
    "granny_inventory_drop_v1": ("Inventory.PlanDrop", 3),
    "granny_pick_ray_can_act_v1": ("PickRay.CanAct", 4),
    "granny_pick_ray_exit_v1": ("PickRay.PlanExit", 2),
    "granny_door_ray_latch_noise_v1": ("DoorRay.ShouldSendLatchNoise", 2),
    "granny_player_timer_action_v1": ("PlayerStatus.GetTimerAction", 3),
}


def emit(out):
    src = (REF / SOURCE).read_bytes()
    if hashlib.sha256(src).hexdigest() != DIGEST:
        raise ValueError("Review this decompiler output before compiling it")
    blocks = re.split(
        r"(?=^/\* granny_\w+ \| PC RVA )",
        gzip.decompress(src).decode(),
        flags=re.MULTILINE,
    )
    c = [
        "/* Generated from original v1.0.3 PC method bodies. Partial plug-in only. */",
        "#include <stdint.h>",
        "#include <stdbool.h>",
        "typedef uint32_t uint; typedef uint8_t undefined1;",
        '_Static_assert(sizeof(int) == 4, "32-bit int required by original game");',
    ]
    header = ["#pragma once", "#include <stdint.h>"]
    manifest = {}
    for name, (managed, n) in ABI.items():
        (block,) = [
            s.strip() for s in blocks if s.startswith("/* " + name + " | PC RVA ")
        ]
        rva = re.match(r"/\* \w+ \| PC RVA (0x[0-9a-f]+)", block)[1]
        symbol = name + "_" + rva[2:]
        # Keep the body unchanged. Give the decompiler symbol internal linkage;
        # never export its possibly narrowed return type as the P/Invoke ABI.
        block, nsub = re.subn(
            r"\n(?=(?:bool|int|char|undefined1) " + symbol + r"\()", "\nstatic ", block
        )
        if nsub != 1:
            raise ValueError(f"Unexpected signature for {name}")
        args = [f"a{i}" for i in range(n)]
        prototype = f"int32_t {name}(" + ", ".join("int32_t " + a for a in args) + ")"
        c.extend(
            [
                block,
                '__attribute__((visibility("default"))) '
                + prototype
                + " { return (int32_t)"
                + symbol
                + "("
                + ", ".join(args)
                + "); }",
            ]
        )
        header.append(prototype + ";")
        manifest[name] = {"pc_rva": rva, "extern": managed, "int32_arguments": n}
    out.mkdir(parents=True, exist_ok=True)
    (out / "original-decisions.c").write_text("\n\n".join(c) + "\n")
    (out / "original-decisions.h").write_text("\n".join(header) + "\n")
    (out / "methods.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    emit(p.parse_args().out)
