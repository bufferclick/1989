"""Select gameplay-only Rust plug-in exports behind the recovered IL2CPP calls.
Provide resolved RIP-relative numeric constants alongside headless C pseudocode.
"""

import bisect
import json
import re
import sys
from pathlib import Path

import pefile
from capstone import CS_ARCH_X86, CS_MODE_64, Cs
from capstone.x86 import X86_OP_MEM, X86_REG_RIP
from unpack import SEED

GAME_PREFIXES = (
    "granny_days_",
    "granny_item_spawn_slot_",
    "granny_puzzle_",
    "granny_seed_escape_puzzle_",
    "granny_seed_items_reachable_",
    "granny_seed_eligible_areas_",
    "granny_zone_preset_spawn_",
    "granny_house_enemy_profile_",
    "granny_enemy_door_step_",
    "granny_mobile_",
    "granny_inventory_",
    "granny_crouch_",
    "granny_kick_hatch_",
    "granny_broken_floor_break_",
    "granny_plank_placement_trigger_",
    "granny_vent_trigger_push_",
    "granny_mom_crawl_handle_",
    "granny_trigger_mom_crawl_",
    "granny_melon_contain_",
    "granny_compartment_",
    "granny_steal_door_hit_",
    "granny_screwdriver_can_",
    "granny_door_ray_",
    "granny_pick_ray_can_act_",
    "granny_pick_ray_exit_",
    "granny_player_run_timer_",
    "granny_player_timer_action_",
    "granny_enemy_vision_",
    "granny_house_enemy_motion_",
    "granny_house_enemy_gate_",
    "granny_enemy_route_",
)


def collect(pc, mapping, work, out):
    obj = pefile.PE(pc / SEED)
    base = obj.OPTIONAL_HEADER.ImageBase
    exports = sorted(
        (f.address, f.name.decode())
        for f in obj.DIRECTORY_ENTRY_EXPORT.symbols
        if f.name
    )
    layouts = {
        p.struct.BeginAddress: p.struct.EndAddress
        for p in obj.DIRECTORY_ENTRY_EXCEPTION
    }
    cs = Cs(CS_ARCH_X86, CS_MODE_64)
    cs.detail = True
    rows = []
    values = {}
    addresses = sorted({a for a, _ in exports})
    for a, n in exports:
        if not n.startswith(GAME_PREFIXES):
            continue
        # Identical leaf functions can share an RVA after link-time folding.
        i = bisect.bisect_right(addresses, a)
        size = layouts.get(a, addresses[i] if i < len(addresses) else a + 1024) - a
        if not 0 < size <= 0x10000:
            raise ValueError((n, size))
        rows.append(f"{a:x}\t{size:x}\t{n}\n")
        data = []
        for ins in cs.disasm(obj.get_data(a, size), base + a):
            for op in ins.operands:
                if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP:
                    addr = ins.address + ins.size + op.mem.disp
                    v = obj.get_data(addr - base, min(max(op.size, 1), 16))
                    if v:
                        data.append((hex(addr), v.hex()))
        values[n] = dict(data)
    work.mkdir(exist_ok=True)
    (work / "selected.tsv").write_text("".join(rows))
    (work / "targets.tsv").write_text("")
    (out / "plugin-constants.json").write_text(json.dumps(values, indent=2) + "\n")
    txt = (mapping / "dump.cs").read_text(encoding="utf-8-sig")
    blocks = []
    for m in re.finditer(
        r"^((?:public|internal|private) [^\n]*?\b(?:class|enum|struct) ([^\s:]+)[^\n]*\n\{.*?^\})",
        txt,
        re.MULTILINE | re.DOTALL,
    ):
        name = m[2]
        block = m[1]
        if name.split(".")[0] in (
            "DoorRay",
            "Inventory",
            "PickRay",
            "MobileFPS",
            "CrouchHolder",
            "KickHatch",
            "VentTriggerPush",
            "MomCrawlHandle",
            "TriggerMomCrawl",
            "MelonContainItem",
            "CompartmentItemSetup",
            "StealDoorHit",
            "ScrewdriverCan",
            "PlayerStatus",
            "Days",
            "HandlePuzzles",
            "ItemPresetSetup",
            "AnimatedStuff",
            "Eyes_Granny",
            "Escapes",
            "AI_Granny",
        ) or re.search(
            r"\b(?:Mobile(?:Look|Speeds|Gait|Strafe|Pitch)|(?:Step)?RunTimer|TryCrouch|granny_mobile_look_v1)\s*\(",
            block,
        ):
            blocks.append(block)
    import gzip

    (out / "plugin-bindings.cs.gz").write_bytes(
        gzip.compress("\n".join(blocks).encode(), mtime=0)
    )


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:5]))
