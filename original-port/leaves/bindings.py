"""Restore proven seed plug-in P/Invoke names, not fake implementations.
Keep Windows/API dependencies out of the Android plug-in. Match both the data
references in the native wrapper and the managed signature in the original script.
"""

import argparse
import gzip
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import pefile
from capstone import CS_ARCH_X86, CS_MODE_64, Cs
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_REG_RIP

MODULE = b"granny_seed_graph"


def normalized(sig, cls):
    sig = (
        sig.removesuffix(" { }")
        .removesuffix(";")
        .replace("unsafe ", "")
        .replace(cls + ".", "")
    )
    return re.sub(r"\s+", "", sig)


def link(text, decl, cls, name):
    """No edit unless exactly one original Preservesig-only extern matches."""
    target = normalized(decl, cls)
    at = re.compile(
        r"^\t\[PreserveSig\]\n(?P<sig>\t[^\n]*\bextern [^\n]+;)$", re.MULTILINE
    )
    matches = [m for m in at.finditer(text) if normalized(m["sig"], cls) == target]
    if len(matches) != 1:
        return None
    m = matches[0]
    attr = f'\t[System.Runtime.InteropServices.DllImport("granny_seed_graph", EntryPoint = "{name}", ExactSpelling = true, CallingConvention = System.Runtime.InteropServices.CallingConvention.Cdecl)]\n'
    return text[: m.start()] + attr + m["sig"] + text[m.end() :]


def run(pc, ref, project, report):
    idx = json.loads(gzip.decompress((ref / "index.json.gz").read_bytes()))
    binary = pc / "GameAssembly.dll"
    with binary.open("rb") as f:
        if (
            hashlib.file_digest(f, "sha256").hexdigest()
            != idx["binaries"]["GameAssembly.dll"]
        ):
            raise ValueError("PE/index mismatch")
    pe = pefile.PE(str(binary), fast_load=True)
    dis = Cs(CS_ARCH_X86, CS_MODE_64)
    dis.detail = True
    exports = {
        b.encode("ascii") for names in idx["plugin_exports"].values() for b in names
    }
    names = {t["id"]: t for t in idx["types"]}
    sources = {}
    rows = []
    seen = set()
    changed = {}
    spans = {}
    for i in range(4):
        with gzip.open(ref / (str(i) + ".c.gz"), "rt") as stream:
            for line in stream:
                m = re.match(
                    r"^/\* PC RVA 0x([\da-f]+) \| .* \| analysis window: (\d+) \*/",
                    line,
                )
                if m:
                    spans[int(m[1], 16)] = int(m[2])
    for p in (project / "Assets").rglob("*.cs"):
        sources.setdefault(p.stem, []).append(p)
    for method in idx["methods"]:
        t = names[method["type_id"]]
        decl = method["declaration"]
        a = method["rva"]
        cls = t["type"]
        if " extern " not in decl or t["image"] not in (
            "Assembly-CSharp.dll",
            "Assembly-CSharp-firstpass.dll",
        ):
            continue
        dests = {}
        sizes = set()
        row = {
            "class": cls,
            "managed": decl,
            "rva": hex(a),
            "status": "no-verified-seed-binding",
        }
        rows.append(row)
        if a not in spans:
            continue
        for ins in dis.disasm(pe.get_data(a, spans[a]), a):
            for op in ins.operands:
                if (
                    op.type == X86_OP_IMM
                    and ins.mnemonic == "mov"
                    and ins.operands[0].type == X86_OP_MEM
                ):
                    sizes.add(op.imm)
                if (
                    op.type != X86_OP_MEM
                    or op.mem.base != X86_REG_RIP
                    or ins.mnemonic != "lea"
                ):
                    continue
                r = ins.address + ins.size + op.mem.disp
                raw = pe.get_data(r, 128)
                if raw.startswith(MODULE):
                    dests[MODULE] = r
                elif raw.startswith(b"granny_"):
                    for name in exports:
                        if raw.startswith(name):
                            dests[name] = r
        if MODULE not in dests or len(MODULE) not in sizes:
            continue
        choices = [k for k in dests if k != MODULE and len(k) in sizes]
        if len(choices) != 1:
            continue
        symbol = choices[0]
        name = symbol.decode("ascii")
        seen.add(name)
        row.update(
            module=MODULE.decode("ascii"),
            entry_point=name,
            module_literal=hex(dests[MODULE]),
            entry_literal=hex(dests[symbol]),
            status="verified-name-only",
        )
        paths = sources.get(cls, [])
        if len(paths) != 1 or t["namespace"]:
            continue
        p = paths[0]
        text = changed.get(p) or p.read_text(encoding="utf-8-sig")
        new = link(text, decl, cls, name)
        if new is None:
            # The hand-restored Inventory already has these two imports. Do not replace its implementation.
            if cls == "Inventory" and f'EntryPoint = "{name}"' in text:
                row["status"] = "already-bound"
            continue
        changed[p] = new
        row.update(status="bound", file=str(p.relative_to(project)))
    for p, text in changed.items():
        p.write_text(text)
    counts = dict(Counter(r["status"] for r in rows))
    report.write_text(
        json.dumps(
            {
                "binary_sha256": idx["binaries"]["GameAssembly.dll"],
                "outcomes": counts,
                "exports_without_verified_managed_wrapper": sorted(
                    x.decode("ascii") for x in exports if x.decode("ascii") not in seen
                ),
                "methods": rows,
            },
            indent=1,
        )
        + "\n"
    )
    if not {"granny_inventory_pickup_v1", "granny_inventory_drop_v1"}.issubset(seen):
        raise ValueError("Lost known original inventory bindings")
    print(
        f"::notice title=Original plug-in ABI::{len(seen)} distinct exported names traced to native call wrappers; {len(changed)} exported game scripts updated. {counts}. Bindings are not Android implementations."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ["pc", "ref", "project", "report"]:
        p.add_argument(key, type=Path)
    a = p.parse_args()
    run(a.pc, a.ref, a.project, a.report)
