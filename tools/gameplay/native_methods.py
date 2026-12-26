"""Link actual game functions to PE ranges, direct calls and FP operands.
The function bytes (not IL2CPP declaration stubs) are input to Ghidra.
"""

import bisect
import gzip
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

import pefile
from capstone import CS_ARCH_X86, CS_MODE_64, Cs
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_REG_RIP
from unpack import SEED


def run(root, mapping, out, work):
    index = json.loads((out / "level-index.json").read_text())
    game = set(index["gameplay_classes"])
    j = json.loads((mapping / "script.json").read_text())
    pe = pefile.PE(root / "GameAssembly.dll")
    base = pe.OPTIONAL_HEADER.ImageBase
    ranges = {
        r.struct.BeginAddress: r.struct.EndAddress for r in pe.DIRECTORY_ENTRY_EXCEPTION
    }
    names = {
        r["Address"]: r["Name"] for r in reversed(j["ScriptMethod"]) if r["Address"]
    }
    addresses = sorted(set(j["Addresses"] or []) | names.keys())

    def span(a):
        i = bisect.bisect_right(addresses, a)
        # MSVC may split one function into multiple unwind records. The next
        # registered method gives a bounded analysis window, not a byte-exact size.
        return (addresses[i] if i < len(addresses) else ranges.get(a, a)) - a

    def cls(m):
        return m.split("$$")[0].rsplit(".", 1)[-1]

    # Match the actual level's component class, not every similarly named engine/library method.
    candidates = [
        (a, n) for a, n in names.items() if cls(n) in game and 0 < span(a) <= 0x20000
    ]
    active = Counter(cls(n) for _, n in candidates)

    def priority(entry):
        a, n = entry
        cl, m = n.split("$$", 1)
        c = cl.lower()
        core = next(
            (
                i
                for i, s in enumerate(
                    (
                        "mobilefps",
                        "firstperson",
                        "playercontroller",
                        "player",
                        "pickray",
                        "granny",
                        "gamemanager",
                        "door",
                        "escape",
                        "seed",
                        "grandpa",
                        "item",
                    )
                )
                if s in c
            ),
            20,
        )
        trivial = m.startswith((".", "get_", "set_"))
        leaf = (
            0
            if re.search(
                r"crouch|walk|move|look|pickup|drop|open|close|chase|catch|escape|day|trap",
                m,
                re.IGNORECASE,
            )
            else 1
        )
        return (trivial, core, leaf, span(a) > 8192, m, a)

    pick = []
    per = Counter()
    for a, n in sorted(candidates, key=priority):
        if per[cls(n)] < 5 and len(pick) < 80 and span(a) <= 32768:
            pick.append((a, n))
            per[cls(n)] += 1
    # Follow the actual game path beyond the first-pass sample of five per class.
    systems = {
        "HandlePuzzles": r".*",
        "Days": r"ApplySetupAction|StartNew|FinishBedWakeUp|SpawnGrandpaForDay|Start$",
        "AI_Granny": r"(ChooseWaypoint|Update|HasClearCaptureLine|SensorPlayer|StopChase|Awake|ChaseAction)$",
        "Eyes_Granny": r".*",
        "Escapes": r"(EscapeDoor|WaitDoor|Start|Update)$",
        "PickRay": r"(ResolveInteraction|HandleButtonClick1|ClassifyInteraction|TryInteractionHit|PickShooty|Update|TryPickupBox)$",
        "ItemPresetSetup": r".*",
        "Inventory": r".*",
        "AnimatedStuff": r"(Update|Start|Close.*|Open.*)$",
        "CrouchHolder": r".*",
        "MobileFPS": r"(GetTouchInput|Awake|Start|Update)$",
        "WindowJumping": r".*",
        "KickHatch": r".*",
        "EnemyController": r"(Start|StartCrawlingMom|MomFreed|MomFroze|MomShoot|CrawlFaster|Update)$",
        "MomCrawlHandle": r".*",
        "TriggerMomCrawl": r".*",
        "MomActivation": r".*",
        "CarHide": r".*",
        "CarManager": r".*",
        "StealDoorHit": r".*",
        "ScrewDart": r".*",
        "ScrewdriverCan": r".*",
        "ExplodingCoffinItemManagement": r".*",
        "CrowManage": r".*",
        "MelonCut": r".*",
        "MelonContainItem": r".*",
        "CompartmentItemSetup": r".*",
        "GuillotineAnim": r".*",
        "PlayHouseDoor": r".*",
        "Elevator": r".*",
        "TriggerFall": r".*",
        "VentTriggerPush": r".*",
        "BedHide": r"(Button|Update|OnTriggerEnter|OnTriggerExit|Interact).*",
        "BackdoorManage": r".*",
        "AtticDoorManage": r".*",
        "PlankFall": r".*",
        "PlankPlacementTrigger": r".*",
        "TriggerBrokeFloor": r".*",
        "SprintRemovesItself": r".*",
        "PrisonCaptureTrigger": r".*",
        "DoorRay": r"(Update|Awake|ReadTarget|Handle.*|Try.*)$",
        "ObjectsManager": r"(Start|Choose.*|Set.*|Activate.*)$",
    }
    for entry in candidates:
        a, n = entry
        m = n.split("$$", 1)[1]
        cl = cls(n)
        if (
            cl in systems
            and re.fullmatch(systems[cl], m)
            and not m.startswith(".")
            and entry not in pick
        ):
            pick.append(entry)
    # Times at the yields belong to iterator MoveNext, not the public factory.
    for a, n in names.items():
        if (
            n.startswith(
                (
                    "CrowManage.",
                    "GuillotineAnim.",
                    "WindowJumping.",
                    "CrouchHolder.",
                    "VentTriggerPush.",
                    "CarHide.",
                    "CarManager.",
                    "AtticDoorManage.",
                    "PlankFall.",
                    "PlankPlacementTrigger.",
                )
            )
            and n.endswith("$$MoveNext")
            and 0 < span(a) <= 0x20000
            and (a, n) not in pick
        ):
            pick.append((a, n))
    if not pick:
        raise ValueError("No matching native gameplay methods for the level components")
    cs = Cs(CS_ARCH_X86, CS_MODE_64)
    cs.detail = True
    labels = {}
    strings = {r["Address"]: r["Value"] for r in j["ScriptString"]}
    selected = []
    for a, n in pick:
        calls = []
        constants = []
        literals = {}
        data = pe.get_data(a, span(a))
        for ins in cs.disasm(data, base + a):
            for op in ins.operands:
                if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP:
                    addr = ins.address + ins.size + op.mem.disp - base
                    if addr in strings and n.startswith(
                        (
                            "MomCrawlHandle",
                            "EnemyController",
                            "CrowManage",
                            "MelonContainItem",
                            "DoorRay",
                            "PickRay$$ClassifyInteraction",
                            "PickRay$$Update",
                            "CarHide",
                            "CarManager",
                            "AtticDoorManage",
                            "PlankFall",
                            "PlankPlacementTrigger",
                            "CompartmentItemSetup",
                            "ExplodingCoffinItemManagement",
                            "GuillotineAnim",
                            "CrouchHolder",
                            "ScrewdriverCan",
                            "ScrewDart",
                            "StealDoorHit",
                            "VentTriggerPush",
                            "HandlePuzzles",
                        )
                    ):
                        literals[hex(addr)] = strings[addr]
                if (
                    ins.mnemonic in ("jmp", "call")
                    and op.type == X86_OP_IMM
                    and op.imm - base in names
                ):
                    target = op.imm - base
                    labels[target] = names[target]
                    calls.append(names[target])
                elif (
                    op.type == X86_OP_MEM
                    and op.mem.base == X86_REG_RIP
                    and ins.mnemonic.endswith(("ss", "sd"))
                    and op.size in (4, 8)
                ):
                    ptr = ins.address + ins.size + op.mem.disp - base
                    val = pe.get_data(ptr, op.size)
                    if len(val) == op.size:
                        f = struct.unpack("<f" if op.size == 4 else "<d", val)[0]
                        if abs(f) < 1e8:
                            constants.append(
                                [hex(ins.address - base), ins.mnemonic, round(f, 7)]
                            )
        selected.append(
            {
                "rva": hex(a),
                "analysis_window_bytes": span(a),
                "method": n,
                "calls": list(dict.fromkeys(calls)),
                **({"literals": literals} if literals else {}),
                "float_operands": constants,
            }
        )
    # Inferred names stay separate from machine code and the decompiler's output.
    (work / "selected.tsv").write_text(
        "".join(f"{a:x}\t{span(a):x}\t{n}\n" for a, n in pick)
    )
    (work / "targets.tsv").write_text(
        "".join(f"{a:x}\t{n}\n" for a, n in sorted(labels.items()))
    )
    plugin = pefile.PE(root / SEED)
    exports = [
        s.name.decode("ascii", errors="replace")
        for s in plugin.DIRECTORY_ENTRY_EXPORT.symbols
        if s.name
    ]
    report = {
        "assembly": "GameAssembly.dll",
        "architecture": "x86_64-windows",
        "image_base": hex(base),
        "gameplay_method_counts": dict(sorted(active.items())),
        "seed_plugin_exports": exports,
        "selected": selected,
    }
    (out / "native-index.json").write_text(json.dumps(report, indent=2) + "\n")
    # The dumper's classes are declarations + offsets, NOT implementations.
    decl = (mapping / "dump.cs").read_text(encoding="utf-8-sig")
    blocks = []
    for cl in game:
        for match in re.finditer(
            r"^public (?:sealed |abstract )?class "
            + re.escape(cl)
            + r"\b[^\n]*\n\{.*?^\}",
            decl,
            re.MULTILINE | re.DOTALL,
        ):
            blocks.append(match[0])
    (out / "gameplay-declarations.cs.gz").write_bytes(
        gzip.compress("\n".join(sorted(blocks)).encode(), mtime=0)
    )
    print(
        f"::notice title=Gameplay mapping::{len(candidates)} native gameplay method ranges for {len(active)} classes. Sending {len(pick)} nonempty bodies to the decompiler. Seed plug-in: {len(exports)} exports."
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:5]))
