"""Keep the engine calls, literal values, type arguments and scalar operands
referenced by the authored player/ray scripts. For comparing to Ghidra DAT/UNK
labels, not a dump of unrelated strings or a substitute for control flow.
"""

import argparse
import gzip
import hashlib
import json
import math
import re
import struct
from pathlib import Path

import pefile
from capstone import CS_ARCH_X86, CS_MODE_64, Cs
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_REG_RIP

HEADER = re.compile(
    r"^/\* PC RVA 0x([a-f0-9]+) \| [^\n]* \| analysis window: (\d+) \*/", re.MULTILINE
)
ICALL = re.compile(rb"UnityEngine\.[\w.:(),&\[\]`+*/]+")


def run(pc, ref, mapping, dest):
    idx = json.loads(gzip.decompress((ref / "index.json.gz").read_bytes()))
    binary = pc / "GameAssembly.dll"
    with binary.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != idx["binaries"][binary.name]:
            raise ValueError("PE/index mismatch")
    ty = {
        t["id"]: t["type"]
        for t in idx["types"]
        if t["image"]
        in {
            "Assembly-CSharp.dll",
            "Assembly-CSharp-firstpass.dll",
            "BakeryRuntimeAssembly.dll",
            "ootii.dll",
        }
    }
    # Keep project-wide code and literal xrefs, not just a manually selected gameplay slice.
    methods = {
        m["rva"]: ty[m["type_id"]] + "." + m["declaration"]
        for m in idx["methods"]
        if m["type_id"] in ty and m["rva"] > 0
    }
    j = json.loads(mapping.read_bytes())
    literals = {r["Address"]: r["Value"] for r in j["ScriptString"]}
    meta = {
        r["Address"]: r["Name"]
        for k in ("ScriptMetadata", "ScriptMetadataMethod")
        for r in j[k]
    }
    labels = {
        r["Address"]: r["Name"] for r in reversed(j["ScriptMethod"]) if r["Address"]
    }
    pe = pefile.PE(str(binary), fast_load=True)
    dis = Cs(CS_ARCH_X86, CS_MODE_64)
    dis.detail = True
    table = {}
    spans = {}
    for i in range(4):
        s = gzip.decompress((ref / f"{i}.c.gz").read_bytes()).decode()
        spans.update((int(a, 16), int(n)) for a, n in HEADER.findall(s))
    for a, method in sorted(methods.items()):
        refs = {}
        calls = {}
        for ins in dis.disasm(pe.get_data(a, spans[a]), a):
            for op in ins.operands:
                if (
                    op.type == X86_OP_IMM
                    and ins.mnemonic in ("call", "jmp")
                    and op.imm in labels
                ):
                    calls[hex(op.imm)] = labels[op.imm]
                if op.type != X86_OP_MEM or op.mem.base != X86_REG_RIP:
                    continue
                target = ins.address + ins.size + op.mem.disp
                h = hex(target)
                if h in refs:
                    continue
                if target in literals:
                    kind = "string"
                    v = literals[target]
                    # Outside the inspected gameplay classes retain literal RVAs,
                    # not potentially private SDK/configuration string contents.
                    if method.partition(".")[0] not in {
                        "MobileFPS",
                        "PickRay",
                        "DoorRay",
                        "PlayerViewSettings",
                        "ItemSeedData",
                        "CrouchHolder",
                        "FallingHolder",
                        "Inventory",
                        "ItemSpawn",
                        "ItemDefs",
                        "RayRemoveTraps",
                        "AnimatedStuff",
                    }:
                        kind = "string-location"
                        v = {"length": len(v)}
                elif target in meta:
                    kind = "metadata"
                    v = meta[target]
                else:
                    # Some RIP displacements can point to zero-filled virtual storage.
                    if not pe.get_section_by_rva(target):
                        continue
                    raw = pe.get_data(target, 240)
                    name = raw.split(b"\0", 1)[0]
                    if ins.mnemonic == "lea" and ICALL.fullmatch(name):
                        kind = "icall"
                        v = name.decode("ascii")
                    elif (
                        ins.mnemonic.endswith(("ss", "sd"))
                        and op.size in (4, 8)
                        and len(raw) >= op.size
                    ):
                        kind = "scalar"
                        v = struct.unpack(
                            "<f" if op.size == 4 else "<d", raw[: op.size]
                        )[0]
                        if not math.isfinite(v):
                            continue
                    elif (
                        method.startswith("MobileFPS.")
                        and ins.mnemonic == "mov"
                        and op.size == 4
                        and len(raw) >= 4
                        and not (
                            pe.get_section_by_rva(target).Characteristics & 0x80000000
                        )
                    ):
                        # A GP register may carry IEEE-754 bits. Keep bits, not an inferred type.
                        kind = "read-only-dword"
                        v = raw[:4].hex()
                    else:
                        continue
                refs[h] = {"kind": kind, "value": v, "instruction": hex(ins.address)}
        table[hex(a)] = {"method": method, "refs": refs, "direct": calls}
    # The view settings call an unlabelled numeric rounding helper. Keep the short
    # listing so the handling of half values can be checked rather than guessed.
    helper = []
    for address, _, op, args in dis.disasm_lite(pe.get_data(0x54F0, 192), 0x54F0):
        helper.append([hex(address), op, args])
        if op == "ret":
            break
    dest.write_bytes(
        gzip.compress(
            json.dumps(
                {
                    "sha256": idx["binaries"][binary.name],
                    "methods": table,
                    "sensitivity_rounding_helper": helper,
                },
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode(),
            mtime=0,
        )
    )
    print(
        f"::notice title=Player operand map::{len(table)} distinct method windows annotated from the pinned game and metadata. This labels references; it does not verify a translated body."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ["pc", "ref", "mapping", "dest"]:
        p.add_argument(key, type=Path)
    a = p.parse_args()
    run(a.pc, a.ref, a.mapping, a.dest)
