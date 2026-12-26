"""Resolve only the PC operands used by the pickup input and inventory restoration.
The decompiler's DAT/UNK labels are not time values, engine APIs or managed types.
"""

import json
import re
import struct

from capstone import CS_ARCH_X86, CS_MODE_64, Cs
from capstone.x86 import X86_OP_MEM, X86_REG_RIP


def trace(pe, mapping, spans, out):
    dis = Cs(CS_ARCH_X86, CS_MODE_64)
    dis.detail = True
    metadata = {
        r["Address"]: r["Name"]
        for k in ["ScriptMetadata", "ScriptMetadataMethod"]
        for r in mapping[k]
    }
    relevant = {
        0x3DD670: "PickRay.InteractionPress.Read",
        0x38DE30: "Inventory.PlanDrop",
        0x38DEC0: "Inventory.PlanPickup",
        0x38DF50: "Inventory.DropLogic",
        0x38E600: "Inventory.EquipItem",
        0x38E900: "Inventory.ctor",
    }
    result = {}
    for start, method in relevant.items():
        operands = {}
        for ins in dis.disasm(pe.get_data(start, spans[start]), start):
            for op in ins.operands:
                if op.type != X86_OP_MEM or op.mem.base != X86_REG_RIP:
                    continue
                a = ins.address + ins.size + op.mem.disp
                raw = pe.get_data(a, 185)
                text = raw.split(b"\0", 1)[0]
                if ins.mnemonic == "lea" and re.fullmatch(
                    rb"(?:UnityEngine\.[\w.:(),&]+|granny_inventory_\w+|granny_seed_graph)",
                    text,
                ):
                    v = text.decode("ascii")
                elif ins.mnemonic == "addss" and op.size == 4:
                    v = struct.unpack("<f", raw[:4])[0]
                elif a in metadata and ins.mnemonic in ("lea", "mov"):
                    v = metadata[a]
                else:
                    continue
                operands[hex(a)] = {"instruction": hex(ins.address), "value": v}
        result[method] = operands
    (out / "input-operands.json").write_text(json.dumps(result, indent=2) + "\n")
    for name, d in result.items():
        print(f"::notice title={name} operands::{[v['value'] for v in d.values()]}")
