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

MODULE = b"granny_seed_graph"


def normalized(sig, cls):
    sig = (
        sig.removesuffix(" { }")
        .removesuffix(";")
        .replace("unsafe ", "")
        .replace(cls + ".", "")
    )
    sig = re.sub(r"(\bfloat \w+\s*=\s*0)[fF](?=\s*[,\)])", r"\1", sig)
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


def descriptor(body, read, refs, base, exports):
    """Check the two adjacent pointer/length pairs passed to this build's resolver.

    The Windows module name is an Il2CppNativeChar view (UTF-16); EntryPoint is
    a narrow view. Don't identify a binding just because its text occurs nearby.
    Unrecognized compiler layouts are left alone.
    """
    ptrs = {
        int(slot, 16): int(va, 16) - base
        for slot, va in re.findall(
            r"\b\w*Stack_([0-9a-f]+) = &(?:UNK|DAT)_([0-9a-f]+);", body
        )
    }
    lengths = {
        int(slot, 16): int(n, 0)
        for slot, n in re.findall(
            r"\b\w*Stack_([0-9a-f]+) = (0x[0-9a-f]+|[0-9]+);", body
        )
    }
    calls = re.findall(r"FUN_1801f6bd0\(&\w*Stack_([0-9a-f]+)\)", body)
    if len(calls) != 1:
        return None
    slot = int(calls[0], 16)
    module, entry = ptrs.get(slot), ptrs.get(slot - 16)
    length = lengths.get(slot - 24, 0)
    if (
        module not in refs
        or entry not in refs
        or lengths.get(slot - 8) != len(MODULE)
        or not 0 < length <= 120
    ):
        return None
    wide = MODULE.decode("ascii").encode("utf-16-le")
    if read(module, len(wide)) != wide and read(module, len(MODULE)) != MODULE:
        return None
    name = read(entry, length)
    if name not in exports:
        return None
    return name.decode("ascii"), module, entry


def run(pc, ref, project, report):
    import pefile
    from capstone import CS_ARCH_X86, CS_MODE_64, Cs
    from capstone.x86 import X86_OP_MEM, X86_REG_RIP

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
    bodies = {}
    for i in range(4):
        with gzip.open(ref / (str(i) + ".c.gz"), "rt") as stream:
            for match in re.finditer(
                r"^/\* PC RVA 0x([0-9a-f]+) \| [^\n]* \| analysis window: (\d+) \*/(.*?)(?=^/\* PC RVA |\Z)",
                stream.read(),
                re.MULTILINE | re.DOTALL,
            ):
                bodies[int(match[1], 16)] = int(match[2]), match[3]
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
        row = {
            "class": cls,
            "managed": decl,
            "rva": hex(a),
            "status": "no-verified-seed-binding",
        }
        rows.append(row)
        if a not in bodies:
            continue
        bound, body = bodies[a]
        refs = {
            ins.address + ins.size + op.mem.disp
            for ins in dis.disasm(pe.get_data(a, bound), a)
            if ins.mnemonic == "lea"
            for op in ins.operands
            if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP
        }
        matched = descriptor(
            body, pe.get_data, refs, pe.OPTIONAL_HEADER.ImageBase, exports
        )
        if matched is None:
            continue
        name, module, entry = matched
        seen.add(name)
        row.update(
            module=MODULE.decode("ascii"),
            entry_point=name,
            module_literal=hex(module),
            entry_literal=hex(entry),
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
