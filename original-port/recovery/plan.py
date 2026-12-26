"""Index both original script assemblies, including nested types, coroutines,
generic instantiations, and linker-folded aliases. An RVA is not a C# body.
The adjacent address is an analysis boundary, not a claimed method length.
"""

import argparse
import bisect
import hashlib
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path

from extract import PLUGIN, ZIP_SHA

GAME_IMAGES = {"Assembly-CSharp.dll", "Assembly-CSharp-firstpass.dll"}
# Vendor code used by authored scene components; engine and online SDKs remain dependencies.
IMAGES = GAME_IMAGES | {"BakeryRuntimeAssembly.dll", "ootii.dll"}
SHARDS = 4
IMAGE = re.compile(r"^// Image \d+: (.+?) - (\d+)\s*$", re.MULTILINE)
TYPE = re.compile(r"^([^\n]+?) // TypeDefIndex: (\d+)\s*\n\{", re.MULTILINE)
METHOD = re.compile(
    r"^\t// RVA: (-1|0x[\da-fA-F]+) Offset: [^\n]+\n\t([^\n]+)", re.MULTILINE
)
GENERIC = re.compile(
    r"^\t\|-RVA: (-1|0x[\da-fA-F]+) [^\n]+\n((?:\t\|-(?!RVA:)[^\n]+\n)+)", re.MULTILINE
)


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def declarations(text):
    images = sorted((int(start), name) for name, start in IMAGE.findall(text))
    if not GAME_IMAGES.issubset({n for _, n in images}):
        raise ValueError("Both original game images must be present")
    starts = [i for i, _ in images]
    methods, types, blocks = [], [], []
    for block in re.split(r"(?=^// Namespace: )", text, flags=re.MULTILINE)[1:]:
        ty = TYPE.search(block)
        if not ty:
            raise ValueError("Dumper emitted an unindexed type")
        index = int(ty[2])
        image = images[bisect.bisect_right(starts, index) - 1][1]
        if image not in IMAGES:
            continue
        # Do not publish string literal values from declarations. The name and type suffice.
        block = re.sub(r'"(?:\\.|[^"\\])*"', '"<string>"', block)
        blocks.append(block)
        ns = block.partition("\n")[0].removeprefix("// Namespace: ").strip()
        typename = re.search(
            r"\b(?:class|struct|interface|enum)\s+(.+?)(?:\s+:|$)", ty[1]
        )[1].strip()
        types.append({"id": index, "image": image, "type": typename, "namespace": ns})
        found = list(METHOD.finditer(block))
        for i, m in enumerate(found):
            decl = m[2].strip()
            end = found[i + 1].start() if i + 1 < len(found) else len(block)
            generics = [
                {
                    "rva": int(g[1], 0),
                    "names": [s.strip()[2:] for s in g[2].splitlines()],
                }
                for g in GENERIC.finditer(block, m.end(), end)
            ]
            methods.append(
                {
                    "type_id": index,
                    "declaration": decl,
                    "rva": int(m[1], 0),
                    "instantiations": generics,
                }
            )
    if not methods:
        raise ValueError("No original methods indexed")
    return images, types, methods, blocks


def windows(pe, selected, registered):
    sections = [
        (s.VirtualAddress, s.VirtualAddress + s.Misc_VirtualSize)
        for s in pe.sections
        if s.Characteristics & 0x20000000
    ]
    bounds = sorted(set(registered) | set(selected))
    result = {}
    for a in sorted(selected):
        end = next((hi for lo, hi in sections if lo <= a < hi), None)
        if end is None:
            raise ValueError(f"RVA outside an executable section: {a:x}")
        k = bisect.bisect_right(bounds, a)
        result[a] = min(end, bounds[k] if k < len(bounds) else end) - a
    return result


def stage(pe, symbols, spans, aliases, folders):
    from capstone import CS_ARCH_X86, CS_MODE_64, Cs

    disasm = Cs(CS_ARCH_X86, CS_MODE_64)
    labels = dict(symbols)
    labels.update({a: names[0] for a, names in aliases.items()})
    selections = [[] for _ in folders]
    loads = [0] * len(folders)
    for a in sorted(spans, key=lambda a: (-spans[a], a)):
        k = min(range(len(loads)), key=loads.__getitem__)
        selections[k].append(a)
        loads[k] += spans[a]
    for folder, addresses in zip(folders, selections):
        folder.mkdir(parents=True)
        links = set(addresses)
        for a in addresses:
            for _, _, op, operand in disasm.disasm_lite(pe.get_data(a, spans[a]), a):
                if op in ("call", "jmp") and re.fullmatch(r"0x[0-9a-f]+", operand):
                    links.add(int(operand, 16))

        def safe(s):
            return re.sub(r"[^a-zA-Z0-9_.$]", "_", s)[:200]

        (folder / "symbols.tsv").write_text(
            "".join(f"{a:x}\t{safe(labels[a])}\n" for a in sorted(links) if a in labels)
        )
        (folder / "functions.tsv").write_text(
            "".join(
                f"{a:x}\t{spans[a]:x}\t{safe(labels[a])}\n" for a in sorted(addresses)
            )
        )


def run(pc, mapping, work, public):
    import pefile
    from input_operands import trace

    public.mkdir(parents=True)
    work.mkdir(parents=True)
    j = json.loads((mapping / "script.json").read_bytes())
    images, types, methods, blocks = declarations(
        (mapping / "dump.cs").read_text(encoding="utf-8-sig")
    )
    (public / "game-declarations.cs.txt").write_text("".join(blocks))
    code = pc / "GameAssembly.dll"
    plugin = pc / PLUGIN
    pe = pefile.PE(str(code))
    dll = pefile.PE(str(plugin))
    names = {
        r["Address"]: r["Name"] for r in reversed(j["ScriptMethod"]) if r["Address"]
    }
    lookup = {t["id"]: t["type"] for t in types}
    names_for = defaultdict(list)
    for m in methods:
        a = m["rva"]
        if a > 0:
            names_for[a].append(
                lookup[m["type_id"]]
                + "$$"
                + m["declaration"].partition("(")[0].split()[-1]
            )
        for g in m["instantiations"]:
            if g["rva"] > 0:
                names_for[g["rva"]].extend(g["names"])
    game = windows(pe, names_for, set(names) | set(j["Addresses"] or []))
    trace(pe, j, game, public)
    exports = defaultdict(list)
    for s in dll.DIRECTORY_ENTRY_EXPORT.symbols:
        if not s.name or s.forwarder:
            raise ValueError("Unresolved plugin export")
        exports[s.address].append(s.name.decode("ascii"))
    entries = {r.struct.BeginAddress for r in dll.DIRECTORY_ENTRY_EXCEPTION}
    native = {a: exports.get(a) or [f"internal_{a:x}"] for a in set(exports) | entries}
    spans = windows(dll, native, native)
    stage(pe, names, game, names_for, [work / str(i) for i in range(SHARDS)])
    stage(dll, {}, spans, native, [work / "plugin"])
    report = {
        "input_zip_sha256": ZIP_SHA,
        "binaries": {p.name: digest(p) for p in [code, plugin]},
        "images": [
            {"type_start": a, "name": n, "target": n in IMAGES} for a, n in images
        ],
        "types": types,
        "methods": methods,
        "game_rvas": sorted(game),
        "plugin_exports": dict(exports),
        "plugin_rvas": sorted(spans),
    }
    (public / "index.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n"
    )
    shutil.copyfile(code, work / code.name)
    shutil.copyfile(plugin, work / plugin.name)
    print(
        f"::notice title=Original code scope::{len(types)} game types; {len(methods)} declarations; {len(game)} distinct mapped game entries; {sum(map(len, exports.values()))} plugin exports, {len(spans)} plugin entries including PE unwind starts."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ["pc", "mapping", "work", "public"]:
        p.add_argument(k, type=Path)
    a = p.parse_args()
    run(a.pc, a.mapping, a.work, a.public)
