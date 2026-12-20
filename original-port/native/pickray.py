"""Recover the rest of the v1.0.3 PickRay native ABI. The classifier's records
come from the DLL's read-only tables, not from the Unity object names or from
sampling DLL output. Oracle results are used only in the separate test driver.
"""

import argparse
import ctypes as ct
import gzip
import hashlib
import itertools
import json
import re
import struct
from pathlib import Path

import doorray

NATIVE = Path(__file__).resolve().parents[1] / "reference/native"
DLL_SHA = "c8d1686d946bef2b5250a6a474568e023aaf5bae62e0f5d79206eb57abd1b4d7"
SOURCE_SHA = "5b323767abd3fc6775c900d3941307193d561f33512d0e810bbb5487a24bac42"
P = "granny_pick_ray_"
# The other two (can_act and exit) are emitted by native/emit.py.
ABI = {
    "classify": ("i", "itn"),
    "available": ("i", "iuf"),
    "ammo_ui": ("u", "f"),
    "dart": ("i", "ii"),
    "drop_kind": ("i", "u"),
    "equipment": ("i", "ui"),
    "piece": ("i", "u"),
    "hint": ("i", "iiif"),
    "reload": ("s", "iiif"),
    "double_barrel": ("s", "f"),
    **doorray.ABI,
}
# `t` is a UTF-16 pointer; its code-unit count (`n`) is pointer-sized.
TYPES = {
    "i": "int32_t",
    "u": "uint32_t",
    "f": "float",
    "s": "struct pick_step",
    "t": "const uint16_t *",
    "n": "uintptr_t",
    "d": "struct door_detail",
}
GHD = {
    "available",
    "ammo_ui",
    "dart",
    "drop_kind",
    "equipment",
    "piece",
    "door_fallback",
    "door_mechanism",
}


def symbol(key):
    if key.startswith("door_"):
        return "granny_door_ray_" + key[5:] + "_v1"
    return P + key + "_v1"


def proto(key, args=True):
    ret, params = signature(key)
    return (
        TYPES[ret]
        + " "
        + symbol(key)
        + "("
        + ", ".join(
            TYPES[t] + (" a" + str(i) if args else "") for i, t in enumerate(params)
        )
        + ")"
    )


def signature(key):
    return ABI[key]


def get_tables(dll):
    import pefile

    if hashlib.sha256(dll.read_bytes()).hexdigest() != DLL_SHA:
        raise ValueError("Need the unchanged release plug-in")
    pe = pefile.PE(str(dll), fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase

    def read(r, n):
        sec = pe.get_section_by_rva(r)
        if (
            not sec
            or sec.Characteristics & 0x80000000
            or not (
                sec.VirtualAddress
                <= r
                < r + n
                <= sec.VirtualAddress + sec.SizeOfRawData
            )
        ):
            raise ValueError(f"Unexpected table address {r:#x}")
        data = pe.get_data(r, n)
        if len(data) != n:
            raise ValueError("Incomplete table")
        return data

    def record(r):
        ptr, n, target = struct.unpack("<QQI", read(r, 20))
        if not 1 <= n <= 32 or not 1 <= target <= 92:
            raise ValueError("Unexpected classifier record")
        return {
            "rva": hex(r),
            "text_rva": hex(ptr - base),
            "text": read(ptr - base, n).decode("ascii"),
            "target": target,
        }

    # PC 0xa3e0: scene bucket indexed by UTF-16 length, then 24-byte
    # {narrow bytes*, byte length, target} records. Keep order, including aliases.
    buckets = []
    scene = []
    for length in range(1, 33):
        lo, hi = struct.unpack("<QQ", read(0x2E1D8 + 16 * length, 16))
        if not (0 <= lo <= hi <= 96):
            raise ValueError("Unexpected scene bucket")
        batch = [record(0x2E830 + 24 * i) for i in range(lo, hi)]
        if any(len(r["text"]) != length for r in batch):
            raise ValueError("Scene length index mismatch")
        buckets.append([len(scene), len(scene) + len(batch)])
        scene.extend(batch)
    source = (NATIVE / "plugin.c.gz").read_bytes()
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA:
        raise ValueError("Unreviewed decompilation")
    body = (
        gzip.decompress(source)
        .decode()
        .split("/* PC RVA 0x5aa0 |", 1)[1]
        .split("/* PC RVA", 1)[0]
    )
    return {
        **doorray.tables(body, read, record),
        "dll_sha256": DLL_SHA,
        "classifier_rva": "0xa3e0",
        "scene_buckets": buckets,
        "scene": scene,
        "tag": [record(0x2EFC8 + i * 24) for i in range(8)],
        "item": [record(0x2F0B8 + i * 24) for i in range(6)],
        "hint_counts": struct.unpack("<fff", read(0x2F20C, 12)),
    }


def emit(data, out):
    native = (NATIVE / "plugin.c.gz").read_bytes()
    j = json.loads(gzip.decompress((NATIVE / "index.json.gz").read_bytes()))
    if hashlib.sha256(native).hexdigest() != SOURCE_SHA or not (
        data["dll_sha256"] == j["binaries"]["granny_seed_graph.dll"] == DLL_SHA
    ):
        raise ValueError("Unexpected input")
    syms = {n: int(a) for a, ns in j["plugin_exports"].items() for n in ns}
    bodies = {
        int(m[1], 16): m[2]
        for m in re.finditer(
            r"^/\* PC RVA 0x([a-f0-9]+) \| [^\n]+ \*/(.*?)(?=^/\* PC RVA |\Z)",
            gzip.decompress(native).decode(),
            re.MULTILINE | re.DOTALL,
        )
    }
    hdr = [
        "#pragma once",
        "#include <stdint.h>",
        "struct door_detail { int32_t alternate; float speed; };",
        "struct pick_step { float ammo; int32_t action; };",
        '_Static_assert(sizeof(struct pick_step)==8,"original by-value result");',
    ] + [proto(k) + ";" for k in ABI]
    c = [
        "/* v1.0.3: native input to original PickRay. See pick-tables.json for provenance. */",
        '#include "pick-ray.h"',
        "#include <stdbool.h>",
        "typedef uint32_t undefined4;",
        '#define PICK_EXPORT __attribute__((visibility("default")))',
        "struct pick_name {const char *s; uint32_t len; int32_t target;};",
    ]
    for domain in ["scene", "tag", "item", "door"]:
        c += (
            ["static const struct pick_name " + domain + "[] = {"]
            + [
                "{"
                + json.dumps(r["text"])
                + ","
                + str(len(r["text"]))
                + ","
                + str(r["target"])
                + "},"
                for r in data[domain]
            ]
            + ["};"]
        )
    c += [
        "static const uint32_t bucket[32][2] = {"
        + ",".join(f"{{{x[0]},{x[1]}}}" for x in data["scene_buckets"])
        + "};",
        "static const float hint_count[3] = {"
        + ",".join(float(x).hex() + "f" for x in data["hint_counts"])
        + "};",
    ]
    # Translate pointer layout and float/enum struct returns to their real ABI;
    # directly compiling a Ghidra ulonglong return would be wrong on AArch64.
    typed = {
        **doorray.bodies(data),
        "classify": """{
        if (!a1 || ((uintptr_t)a1 & 1u) || !a2 || a2 > 32) return 0;
        const struct pick_name *p; size_t n;
        switch (a0) {
        case 0: p=scene+bucket[a2-1][0]; n=bucket[a2-1][1]-bucket[a2-1][0]; break;
        case 1: p=tag; n=sizeof(tag)/sizeof(*tag); break;
        case 2: p=item; n=sizeof(item)/sizeof(*item); break;
        case 3: {static const uint16_t grid[8]={'H','o','l','e','G','r','i','d'};
                 if(a2!=8) return 0;
                 for(size_t i=0;i<8;i++) {if(a1[i]!=grid[i]) return 0;}
                 return 0x47;}
        default:return 0;}
        for(size_t k=0;k<n;k++){if(p[k].len!=a2)continue;size_t i=0;
           while(i<a2 && a1[i]==(uint8_t)p[k].s[i]) {i++;}
           if(i==a2)return p[k].target;}
        return 0;
    }""",
        "hint": "{return (uint32_t)a0 < 3 && a2 != 0 && a1 == 0 && a3 != hint_count[a0];}",
        "reload": """{if (!a0) return (struct pick_step){a3, !a1 ? 0 : a2 ? 1 : 4};
        if (a3<2.0f) return (struct pick_step){a3+1.0f, a3==0.0f ? 2 : 3};
        return (struct pick_step){a3,1};}""",
        "double_barrel": """{if(a0==1.0f) return (struct pick_step){0.0f,1};
        if(a0==2.0f) return (struct pick_step){1.0f,2};
        return (struct pick_step){a0,0};}""",
    }
    defs = json.loads((out / "methods.json").read_text())
    bindings = json.loads(
        gzip.decompress((NATIVE / "seed-interop.json.gz").read_bytes())
    )["methods"]
    decls = {
        r["entry_point"]: r["managed"]
        for r in bindings
        if r["class"] in ("PickRay", "DoorRay") and "entry_point" in r
    }
    for k in ABI:
        name = symbol(k)
        rva = syms[name]
        block = bodies[rva].strip()
        internal = name + f"_{rva:x}"
        if k in GHD:
            if not re.match(r"^(?:bool|char|int) " + internal + r"\s*\(", block):
                raise ValueError("Review original body: " + name)
            c += ["static " + block]
            body = (
                "{ return ("
                + TYPES[ABI[k][0]]
                + ")"
                + internal
                + "("
                + ",".join("a" + str(i) for i in range(len(signature(k)[1])))
                + "); }"
            )
        else:
            body = typed[k]
        c += ["/* PC " + hex(rva) + " */\nPICK_EXPORT " + proto(k) + " " + body]
        defs[name] = {"pc_rva": hex(rva), "managed": decls[name], "abi": proto(k)}
    (out / "pick-ray.h").write_text("\n".join(hdr) + "\n")
    (out / "pick-ray.c.inc").write_text("#include <stddef.h>\n" + "\n".join(c) + "\n")
    (out / "pick-tables.json").write_text(json.dumps(data, indent=1) + "\n")
    with (out / "original-decisions.c").open("a") as f:
        f.write('\n#include "pick-ray.c.inc"\n')
    with (out / "original-decisions.h").open("a") as f:
        f.write('\n#include "pick-ray.h"\n')
    (out / "methods.json").write_text(json.dumps(defs, indent=1) + "\n")


class Step(ct.Structure):
    _fields_ = [("ammo", ct.c_float), ("action", ct.c_int32)]


def bits(f):
    return struct.unpack("<I", struct.pack("<f", f))[0]


def arguments(k, data):
    if k in doorray.ABI:
        return doorray.arguments(k, data)
    if k == "classify":
        names = {"", "HoleGrid", "missing", "Våse", "🗝"}
        for section in ("scene", "tag", "item"):
            for r in data[section]:
                names.update((r["text"], r["text"].swapcase(), r["text"] + "!"))
        return itertools.product(range(4), sorted(names))
    mask = [*range(33), 0x80000000, 0xFFFFFFFF]
    b = (0, 1)
    ammo = (-1.0, 0.0, 0.25, 1.0, 1.5, 2.0, 3.0, 4.0, 7.0)
    return itertools.product(
        *{
            "available": [range(93), (0, 1, 2, 7), ammo],
            "piece": [mask],
            "drop_kind": [mask],
            "equipment": [mask, b],
            "hint": [range(4), b, b, sorted(set(ammo) | set(data["hint_counts"]))],
            "ammo_ui": [ammo],
            "dart": [(0, 1, 2), (0, 1, 2)],
            "reload": [b, b, b, ammo],
            "double_barrel": [ammo],
        }[k]
    )


def record(dll, out):
    data = get_tables(dll)
    (out / "pick-tables.json").write_text(json.dumps(data, indent=1) + "\n")
    lib = ct.CDLL(str(dll.resolve()))
    types = {
        "i": ct.c_int32,
        "u": ct.c_uint32,
        "t": ct.POINTER(ct.c_uint16),
        "n": ct.c_size_t,
        "s": Step,
        "d": doorray.Detail,
        "f": ct.c_float,
    }
    result = {}
    for k in ABI:
        ret, params = signature(k)
        fn = getattr(lib, symbol(k))
        fn.restype = types[ret]
        fn.argtypes = [types[t] for t in params]
        rows = []
        for args in arguments(k, data):
            if "t" in params:
                raw = args[-1].encode("utf-16-le")
                n = len(raw) // 2
                buf = (ct.c_uint16 * (n + 1)).from_buffer_copy(raw + b"\0\0")
                v = fn(*args[:-1], buf, n)
            else:
                v = fn(*args)
            if ret == "s":
                v = [bits(v.ammo), v.action]
            elif ret == "d":
                v = [bits(v.speed), v.alternate]
            rows.append([*args, v])
        result[k] = rows
    (out / "pick-cases.json").write_text(
        json.dumps(result, separators=(",", ":")) + "\n"
    )
    print(
        f"::notice title=Original PickRay oracle::{sum(map(len, result.values()))} calls to {len(ABI)} typed ray exports from the Windows DLL"
    )


def driver(oracle, out):
    data = json.loads(oracle.read_text())
    src = [
        '#include "original-decisions.h"',
        "#include <stdio.h>",
        "#include <string.h>",
        "static uint32_t bits(float x){uint32_t v;memcpy(&v,&x,4);return v;}",
        "int main(void){unsigned total=0;",
    ]
    for k in ABI:
        ret, params = signature(k)
        special = "t" in params
        rows = data[k]
        arglist = ["a" + str(i) for i in range(len(params))]
        signature_c = ";".join(
            TYPES[t] + " " + n for n, t in zip(arglist, params, strict=True)
        )
        src += ["{"]
        pool = {}

        def lit(t, v):
            return (
                float(v).hex() + "f" if t == "f" else str(v) + ("u" if t == "u" else "")
            )

        if special:
            for *_, name, expected in rows:
                if name in pool:
                    continue
                raw = name.encode("utf-16-le")
                units = list(struct.unpack("<" + "H" * (len(raw) // 2), raw))
                key = "s" + str(len(pool))
                pool[name] = (key, len(units))
                src += [
                    "static const uint16_t "
                    + key
                    + "[]={"
                    + ",".join(map(str, units + [0]))
                    + "};"
                ]
        src += [
            "static const struct {"
            + signature_c
            + ";uint32_t want; int32_t action;} cases[]={"
        ]
        for *args, v in rows:
            vals = (
                [*map(str, args[:-1]), pool[args[-1]][0], str(pool[args[-1]][1])]
                if special
                else [lit(t, x) for t, x in zip(params, args, strict=True)]
            )
            src += [
                "{"
                + ",".join(
                    vals
                    + [
                        str((v[0] if ret in ("s", "d") else v) & 0xFFFFFFFF) + "u",
                        str(v[1] if ret in ("s", "d") else 0),
                    ]
                )
                + "},"
            ]
        src += [
            "};",
            "for(size_t i=0;i<sizeof(cases)/sizeof(*cases);i++){"
            + TYPES[ret]
            + " got="
            + symbol(k)
            + "("
            + ",".join("cases[i]." + x for x in arglist)
            + ");",
        ]
        cond = (
            "bits(got.ammo)!=cases[i].want || got.action!=cases[i].action"
            if ret == "s"
            else "bits(got.speed)!=cases[i].want || got.alternate!=cases[i].action"
            if ret == "d"
            else "(uint32_t)got!=cases[i].want"
        )
        src += [
            f'if({cond}){{fprintf(stderr,"{k} differs at case %zu\\n",i);return 1;}}++total;}}}}'
        ]
    (out / "pick-check.c").write_text(
        "\n".join(src) + '\nprintf("ORIGINAL_PICKRAY_MATCH=%u\\n",total);return 0;}\n'
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["tables", "record", "emit", "driver"])
    p.add_argument("source", type=Path)
    p.add_argument("dest", type=Path)
    a = p.parse_args()
    if a.mode == "tables":
        a.dest.write_text(json.dumps(get_tables(a.source), indent=1) + "\n")
    elif a.mode == "emit":
        emit(json.loads(a.source.read_text()), a.dest)
    elif a.mode == "record":
        record(a.source, a.dest)
    else:
        driver(a.source, a.dest)
