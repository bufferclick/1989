"""Data operands and ABI of DoorRay's decisions, from the pinned plug-in.
Three targets are folded into literal UTF-16 comparisons; all other spellings
(including aliases) are read at the RVAs actually accessed by 0x5aa0.
"""

import ctypes
import itertools
import re
import struct

ABI = {
    "door_target": ("i", "tn"),
    "door_detail": ("d", "iif"),
    "door_ready": ("i", "iu"),
    "door_fallback": ("i", "ii"),
    "door_mechanism": ("i", "iiiii"),
}


class Detail(ctypes.Structure):
    _fields_ = [("alternate", ctypes.c_int32), ("speed", ctypes.c_float)]


def tables(body, read, record):
    bases = {
        int(x, 16) - 0x180000000
        for x in re.findall(r"puVar4 = &UNK_([a-f0-9]+);", body)
    }
    # Four length switches iterate a contiguous subrange of 24-byte records.
    for base, count in [(0x2D6C8, 9), (0x2D990, 6), (0x2DB40, 6), (0x2DC40, 7)]:
        if base not in bases:
            raise ValueError("Unexpected DoorRay table structure")
        bases.update(base + 24 * i for i in range(count))
    rows = [record(r) for r in sorted(bases)]
    # The optimizer did not leave any record pointer for these three cases.
    # Decode each verified straight-line literal, including the Bell result
    # returned as (last_code_unit == 0x65) << 5 rather than an immediate enum.
    for length, target in ((17, 34), (20, 32), (24, 33)):
        label = f"  case {length - 6:#x}:"
        block = body.split(label, 1)[1].split("\n  case ", 1)[0]
        units = {0: int(re.search(r"\*param_1 != (0x[0-9a-f]+|[0-9]+)", block)[1], 0)}
        for at, value in re.findall(
            r"param_1\[(0x[0-9a-f]+|[0-9]+)\] [!=]= (0x[0-9a-f]+|[0-9]+)", block
        ):
            units[int(at, 0)] = int(value, 0)
        if set(units) != set(range(length)):
            raise ValueError("Incomplete inlined door classifier")
        rows.append(
            {
                "text": "".join(chr(units[i]) for i in range(length)),
                "target": target,
                "source": f"inlined UTF-16, length {length}",
            }
        )
    if {r["target"] for r in rows} != set(range(1, 35)) or len(
        {r["text"] for r in rows}
    ) != len(rows):
        raise ValueError(
            "Duplicate spelling or missing door record/direct-return operand"
        )
    seen = {r["text"]: r["target"] for r in rows}
    return {
        "door": rows,
        "door_targets_without_name_record": sorted(
            set(range(1, 35)) - set(seen.values())
        ),
        "door_ready_masks": struct.unpack("<31I", read(0x2F164, 31 * 4)),
    }


def bodies(data):
    return {
        "door_target": """{
            if (!a0 || ((uintptr_t)a0 & 1u) || a1<6 || a1>25) return 0;
            for (size_t k=0;k<sizeof(door)/sizeof(*door);++k) {
                if (door[k].len!=a1) continue;
                size_t i=0; while(i<a1 && a0[i]==(uint8_t)door[k].s[i]) ++i;
                if (i==a1) return door[k].target;
            }
            return 0;
        }""",
        "door_ready": "{static const uint32_t mask[31]={"
        + ",".join(hex(i) + "u" for i in data["door_ready_masks"])
        + "};uint32_t idx=(uint32_t)a0-3u;return idx<31 && ((0x640fc03fu>>idx)&1u) && (a1|mask[idx])==UINT32_MAX;}",
        "door_detail": """{switch(a0){
            case 0x13:return (struct door_detail){a1==0,1.0f};
            case 0x16:return (struct door_detail){a1!=0,1.0f};
            case 0x17:return (struct door_detail){a2!=1.0f,1.0f};
            case 0x18:return (struct door_detail){a2!=2.0f,1.0f};
            case 0x20:return (struct door_detail){0,0.85f};
            default:return (struct door_detail){0,1.0f};}}""",
    }


def arguments(k, data):
    if k == "door_target":
        names = {
            "",
            "missing",
            "Window\0",
            "🗝",
            "BellNoisyInteractive",
            "ToiletNoisyFlushCollider",
            "FlashLightOnTable",
        }
        for row in data["door"]:
            s = row["text"]
            names.update((s, s.swapcase(), s + "!", s[:-1]))
        return ((n,) for n in sorted(names))
    flags = {0, 1, 2, 3, 7, 0xFFFFFFFF}
    for raw in data["door_ready_masks"]:
        need = raw ^ 0xFFFFFFFF
        flags.add(need)
        for i in range(32):
            if need & (1 << i):
                flags.add(need ^ (1 << i))
    return itertools.product(
        *{
            "door_ready": [range(-1, 36), sorted(flags)],
            "door_detail": [range(35), (0, 1), (-1.0, 0.0, 1.0, 2.0, 3.0)],
            "door_fallback": [(0, 1, 2), (0, 1, 2)],
            "door_mechanism": [range(5), *(4 * [(0, 1, 2)])],
        }[k]
    )
