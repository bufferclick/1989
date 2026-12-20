"""Restore only complete, straight-line scalar game methods from the pinned PE.
No inferred call signatures, guessed fields, or 'return default' for unknown code.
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

TYPE = re.compile(
    r"^(?:public|internal|private|protected) [^\n]*?\bclass (\w+)(?:\s+:[^\n]*)? // TypeDefIndex: (\d+)\n\{\n(.*?)^\}",
    re.MULTILINE | re.DOTALL,
)
# Don't interpret pointers, backing fields, struct layouts or packed writes here.
FIELD = re.compile(
    r"^\t(?:public|internal|private|protected) (bool|int|float) (\w+); // 0x([a-fA-F0-9]+)$",
    re.MULTILINE,
)
METHOD = re.compile(
    r"(?P<mods>(?:(?:public|internal|private|protected|static|virtual|override|sealed|new) )+)(?P<type>bool|int|float|void) (?P<name>[A-Za-z_]\w*)\((?:(?P<argtype>bool|int|float) (?P<arg>[A-Za-z_]\w*))?\) \{ \}"
)
OPERAND = re.compile(r"(byte|dword) ptr \[rcx \+ (0x[0-9a-f]+|[0-9]+)\]")
MISSING = {
    "bool": "return false;",
    "int": "return 0;",
    "float": "return 0f;",
    "void": "",
}


def i32(n):
    return (int(n, 0) + 2**31) % 2**32 - 2**31


def lift(ins, method, fields):
    """Return a C# statement only for exact, fully typed leaf bodies through RET."""
    result = method["type"]
    arg = method["arg"]
    argtype = method["argtype"]
    if ins == [("ret", "")]:
        return "" if result == "void" else None
    if len(ins) != 2 or ins[-1] != ("ret", ""):
        return None
    op, operands = ins[0]
    a, sep, b = operands.partition(", ")
    if not sep:
        return None
    if result in ("int", "bool"):
        if (op, a, b) in [("xor", "eax", "eax"), ("xor", "al", "al")]:
            if result == "int" and a == "al":
                return None
            return "return " + ("false" if result == "bool" else "0") + ";"
        if (
            op == "mov"
            and a in ("eax", "al")
            and re.fullmatch(r"-?(?:0x[0-9a-f]+|\d+)", b)
        ):
            num = i32(b)
            if result == "int" and a == "eax":
                return f"return {num};"
            if result == "bool" and num in (0, 1):
                return "return " + str(bool(num)).lower() + ";"
    if result == "float" and a == b == "xmm0" and op == "xorps":
        return "return 0f;"
    if "static" in method["mods"].split():
        return None
    store = result == "void"
    ref = OPERAND.fullmatch(a if store else b)
    if not ref:
        return None
    field = fields.get(int(ref[2], 0))
    value = b if store else a
    if not field:
        return None
    ty, name = field
    if (ref[1] == "byte") != (ty == "bool") or (not store and result != ty):
        return None
    if not store:
        readers = {
            "bool": {("mov", "al"), ("movzx", "eax")},
            "int": {("mov", "eax")},
            "float": {("movss", "xmm0")},
        }
        return "return this." + name + ";" if (op, value) in readers[ty] else None
    writers = {"bool": ("mov", "dl"), "int": ("mov", "edx"), "float": ("movss", "xmm1")}
    if argtype == ty and (op, value) == writers[ty]:
        return f"this.{name} = {arg};"
    if op == "mov" and re.fullmatch(r"-?(?:0x[0-9a-f]+|\d+)", value):
        n = i32(value)
        if ty == "int":
            return f"this.{name} = {n};"
        if ty == "bool" and n in (0, 1):
            return f"this.{name} = {str(bool(n)).lower()};"
    return None


def restore(pc, ref, project, report):
    idx = json.loads(gzip.decompress((ref / "index.json.gz").read_bytes()))
    binary = pc / "GameAssembly.dll"
    with binary.open("rb") as f:
        if (
            hashlib.file_digest(f, "sha256").hexdigest()
            != idx["binaries"]["GameAssembly.dll"]
        ):
            raise ValueError("PE and declaration index differ")
    pe = pefile.PE(str(binary), fast_load=True)
    dis = Cs(CS_ARCH_X86, CS_MODE_64)
    decls = gzip.decompress((ref / "game-declarations.cs.txt.gz").read_bytes()).decode()
    types = {
        int(m[2]): {int(off, 16): (t, n) for t, n, off in FIELD.findall(m[3])}
        for m in TYPE.finditer(decls)
    }
    spans = {}
    for shard in range(4):
        with gzip.open(ref / (str(shard) + ".c.gz"), "rt") as src:
            for line in src:
                m = re.match(
                    r"^/\* PC RVA 0x([a-f0-9]+) \| .* \| analysis window: (\d+) \*/",
                    line,
                )
                if m:
                    spans[int(m[1], 16)] = int(m[2])
    classes = {
        t["id"]: t["type"]
        for t in idx["types"]
        if t["image"] in ("Assembly-CSharp.dll", "Assembly-CSharp-firstpass.dll")
        and not t["namespace"]
        and t["id"] in types
        and re.fullmatch(r"[A-Za-z_]\w*", t["type"])
    }
    files = {}
    changed = {}
    labels = {}
    ledger = []
    for p in project.joinpath("Assets").rglob("*.cs"):
        files.setdefault(p.stem, []).append(p)
    for m in idx["methods"]:
        cls = classes.get(m["type_id"])
        d = METHOD.fullmatch(m["declaration"])
        rva = m["rva"]
        if not cls or not d or rva not in spans:
            continue
        if rva not in labels:
            ins = []
            raw = pe.get_data(rva, min(24, spans[rva]))
            size = 0
            for _, n, op, operands in dis.disasm_lite(raw, rva):
                ins.append((op, operands))
                size += n
                if op == "ret" or len(ins) > 2:
                    break
            labels[rva] = ins, raw[:size].hex()
        ins, raw = labels[rva]
        stmt = lift(ins, d, types[m["type_id"]])
        if stmt is None:
            continue
        row = {
            "type": cls,
            "method": m["declaration"],
            "rva": hex(rva),
            "bytes": raw,
            "statement": stmt,
            "status": "no-exact-stub",
        }
        ledger.append(row)
        candidates = files.get(cls, [])
        if len(candidates) != 1:
            continue
        p = candidates[0]
        source = changed.get(p) or p.read_text(encoding="utf-8-sig")
        if not re.search(
            r"^\s*(?:public|internal) (?:(?:static|abstract|sealed) )?class "
            + cls
            + r"\b",
            source,
            flags=re.MULTILINE,
        ):
            continue
        # Match only a top-level member of this class with identical declaration.
        # Never match property getters by guessing or edit a method already restored by hand.
        signature = m["declaration"].removesuffix(" { }")
        pattern = re.compile(
            r"^(\t" + re.escape(signature) + r"\n\t\{\n)([\s\S]*?)^\t\}", re.MULTILINE
        )
        matches = list(pattern.finditer(source))
        if len(matches) != 1:
            continue
        match = matches[0]
        old = match[2].strip()
        row["file"] = str(p.relative_to(project))
        if stmt == old:
            row["status"] = "existing-body-confirmed"
            continue
        if old not in ("return default;", MISSING[d["type"]]):
            continue
        if d["type"] == "void" and old:
            continue
        if "this." in stmt:
            field = re.search(r"this\.(\w+)", stmt)[1]
            ty = next(t for t, n in types[m["type_id"]].values() if n == field)
            if not re.search(
                r"^\t(?:public|internal|private|protected) "
                + ty
                + " "
                + re.escape(field)
                + r";$",
                source,
                re.MULTILINE,
            ):
                continue
        replacement = match[1] + "\t\t" + stmt + " // v1.0.3 PC " + hex(rva) + "\n\t}"
        changed[p] = source[: match.start()] + replacement + source[match.end() :]
        row["status"] = "restored"
    for p, text in changed.items():
        p.write_text(text)
    report.write_text(
        json.dumps(
            {
                "binary_sha256": idx["binaries"]["GameAssembly.dll"],
                "outcomes": dict(Counter(r["status"] for r in ledger)),
                "methods": ledger,
            },
            indent=1,
        )
        + "\n"
    )
    print(
        f"::notice title=Typed leaf restoration::{len(changed)} original .cs files changed; {dict(Counter(r['status'] for r in ledger))}. A confirmed no-op is not counted as a newly restored implementation."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ["pc", "ref", "project", "report"]:
        p.add_argument(n, type=Path)
    a = p.parse_args()
    restore(a.pc, a.ref, a.project, a.report)
