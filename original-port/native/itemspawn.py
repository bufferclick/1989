"""ItemSpawn's two pure exports. Use the game's by-value struct signatures, not
Ghidra's Windows hidden result pointer as an Android ABI. Only the comparison
step executes the Windows binary. Output from that step never feeds the port.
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

from pickray import DLL_SHA, NATIVE, SOURCE_SHA

SLOT = "granny_item_spawn_slot_v1"
IMPULSE = "granny_item_spawn_impulse_v1"


class Spawn(ct.Structure):
    _fields_ = [("count", ct.c_float)]


class Vector(ct.Structure):
    _fields_ = [(k, ct.c_float) for k in "xyz"]


class Drop(ct.Structure):
    _fields_ = [("forward", Vector), ("force", ct.c_float)]


def emit(out):
    data = (NATIVE / "plugin.c.gz").read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA:
        raise ValueError("Unreviewed plug-in source")
    text = gzip.decompress(data).decode()
    source = []
    for name, rva in [(SLOT, 0x9650), (IMPULSE, 0x9620)]:
        body = re.search(
            rf"^/\* PC RVA {rva:#x} \| {name} \| [^\n]+ \*/\s*([^/].*?)(?=^/\* PC RVA )",
            text,
            re.MULTILINE | re.DOTALL,
        )[1].strip()
        # Ghidra uses NAN(x) to mean an unordered operand, not the C NAN constant.
        source.append("static " + body.replace("NAN(", "isnan("))
    header = """#pragma once
#include <stdint.h>
struct spawn_input { float count; };
struct spawn_vector { float x, y, z; };
struct drop_input { struct spawn_vector forward; float force; };
_Static_assert(sizeof(struct spawn_input)==4 && sizeof(struct drop_input)==16 && sizeof(struct spawn_vector)==12,"v1.0.3 by-value ABI");
"""
    prototypes = {
        SLOT: f"int32_t {SLOT}(struct spawn_input input)",
        IMPULSE: f"struct spawn_vector {IMPULSE}(struct drop_input input)",
    }
    (out / "item-spawn.h").write_text(
        header + "\n".join(p + ";" for p in prototypes.values()) + "\n"
    )
    wrappers = {
        SLOT: f"{{ return {SLOT}_9650(input.count); }}",
        IMPULSE: f"""{{
    float result[3], values[4] = {{input.forward.x,input.forward.y,input.forward.z,input.force}};
    {IMPULSE}_9620(result, values);
    return (struct spawn_vector){{result[0],result[1],result[2]}};
}}""",
    }
    manifest_path = out / "methods.json"
    manifest = json.loads(manifest_path.read_text())
    bindings = {
        r["entry_point"]: r["managed"]
        for r in json.loads(
            gzip.decompress((NATIVE / "seed-interop.json.gz").read_bytes())
        )["methods"]
        if r["class"] == "ItemSpawn"
    }
    for name, proto in prototypes.items():
        source.append(
            '__attribute__((visibility("default"))) ' + proto + " " + wrappers[name]
        )
        manifest[name] = {
            "pc_rva": "0x9650" if name == SLOT else "0x9620",
            "managed": bindings[name],
            "abi": proto,
        }
    (out / "item-spawn.c.inc").write_text(
        '#include "item-spawn.h"\n#include <math.h>\n' + "\n\n".join(source) + "\n"
    )
    for file, include in [
        ("original-decisions.h", "item-spawn.h"),
        ("original-decisions.c", "item-spawn.c.inc"),
    ]:
        with (out / file).open("a") as f:
            f.write(f'\n#include "{include}"\n')
    manifest_path.write_text(json.dumps(manifest, indent=1) + "\n")


def to_bits(f):
    return struct.unpack("<I", struct.pack("<f", f))[0]


def from_bits(n):
    return struct.unpack("<f", struct.pack("<I", n))[0]


def sample(lib):
    slot = getattr(lib, SLOT)
    slot.argtypes, slot.restype = [Spawn], ct.c_int32
    impulse = getattr(lib, IMPULSE)
    impulse.argtypes, impulse.restype = [Drop], Vector
    slots = {
        0,
        0x80000000,
        0x7FC00000,
        0x7F800000,
        0xFF800000,
        to_bits(-1),
        to_bits(1e20),
    }
    for i in range(1, 57):
        word = to_bits(i)
        slots.update((word - 1, word, word + 1, to_bits(i - 0.5)))
    slot_cases = [[word, slot(Spawn(from_bits(word)))] for word in sorted(slots)]
    if dict(slot_cases)[to_bits(27)] != 27 or dict(slot_cases)[to_bits(27.5)] != 0:
        raise ValueError("Unexpected Windows by-value slot signature")
    impulses = []
    for xyz, force in itertools.product(
        ((0.0, 0.0, 1.0), (0.25, -0.5, 0.75), (-0.5, 1, -0.0), (1, -2, 3)),
        (-1.0, 0.0, -0.0, 1.0, 5.0, 2.25),
    ):
        v = impulse(Drop(Vector(*xyz), force))
        impulses.append(
            [
                [to_bits(x) for x in (*xyz, force)],
                [to_bits(v.x), to_bits(v.y), to_bits(v.z)],
            ]
        )
    if impulses[-1][1] != [to_bits(f) for f in (2.25, -4.5, 6.75)]:
        raise ValueError("Unexpected Windows aggregate impulse signature")
    return {"slot": slot_cases, "impulse": impulses}


def record(dll, out):
    if hashlib.sha256(dll.read_bytes()).hexdigest() != DLL_SHA:
        raise ValueError("Expected the unmodified PC release DLL")
    cases = sample(ct.CDLL(str(dll.resolve())))
    out.write_text(
        json.dumps({"dll_sha256": DLL_SHA, **cases}, separators=(",", ":")) + "\n"
    )


def driver(ref, out):
    cases = json.loads(ref.read_text())
    if cases["dll_sha256"] != DLL_SHA:
        raise ValueError("Unexpected oracle source")
    source = [
        '#include "item-spawn.h"',
        "#include <stdio.h>",
        "#include <string.h>",
        "static float asfloat(uint32_t n){float f;memcpy(&f,&n,4);return f;}",
        "static uint32_t bits(float f){uint32_t n;memcpy(&n,&f,4);return n;}",
        "int main(void){",
        "static const struct {uint32_t arg;int want;} slots[]={",
    ]
    for word, number in cases["slot"]:
        source.append(f"{{0x{word:08x}u,{number}}},")
    source += ["};", "static const uint32_t impulses[][7]={"]
    for args, result in cases["impulse"]:
        source.append("{" + ",".join(f"0x{x:08x}u" for x in (*args, *result)) + "},")
    source.append(f"""}};
unsigned checked=0;
for(size_t i=0;i<sizeof(slots)/sizeof(*slots);i++){{
    if ({SLOT}((struct spawn_input){{asfloat(slots[i].arg)}})!=slots[i].want){{fprintf(stderr,"slot mismatch: %zu\\n",i);return 1;}}
    ++checked;
}}
for(size_t i=0;i<sizeof(impulses)/sizeof(*impulses);i++){{
    const uint32_t *p=impulses[i];
    struct drop_input arg={{{{asfloat(p[0]),asfloat(p[1]),asfloat(p[2])}},asfloat(p[3])}};
    struct spawn_vector v={IMPULSE}(arg);
    if(bits(v.x)!=p[4]||bits(v.y)!=p[5]||bits(v.z)!=p[6]){{fprintf(stderr,"drop impulse mismatch: %zu\\n",i);return 1;}}
    ++checked;
}}
printf("ORIGINAL_ITEMSPAWN_MATCH=%u\\n",checked);return 0;
}}""")
    out.write_text("\n".join(source) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    sub.add_parser("emit").add_argument("out", type=Path)
    for name in ("record", "driver"):
        cmd = sub.add_parser(name)
        cmd.add_argument("source", type=Path)
        cmd.add_argument("out", type=Path)
    a = p.parse_args()
    if a.mode == "emit":
        emit(a.out)
    else:
        (record if a.mode == "record" else driver)(a.source, a.out)
