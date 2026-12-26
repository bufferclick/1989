"""Index exact object bytes in the loose Unity banks, including objects that a
project exporter cannot translate. Streamed payloads are separate from an object.
"""

import gzip
import hashlib
import json
import mmap
import re
import sys
from collections import Counter
from pathlib import Path

import UnityPy


def catalog(data, out):
    banks = {}
    objects = {}
    streams = {}
    out.mkdir(exist_ok=False, parents=True)
    for p in sorted(data.rglob("*")):
        if not p.is_file():
            continue
        name = p.relative_to(data).as_posix()
        if p.suffix.lower() in (".ress", ".resource"):
            with p.open("rb") as f:
                streams[name] = {
                    "bytes": p.stat().st_size,
                    "sha256": hashlib.file_digest(f, "sha256").hexdigest(),
                }
        if not (
            p.suffix == ".assets"
            or re.fullmatch(r"level[0-9]+", p.name)
            or p.name
            in ("globalgamemanagers", "unity_builtin_extra", "unity default resources")
        ):
            continue
        sf = UnityPy.load(str(p)).file
        counts = Counter()
        rows = {}
        with (
            p.open("rb") as f,
            mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as content,
        ):
            size = len(content)
            last = 0
            for obj in sorted(
                sf.objects.values(), key=lambda o: (o.byte_start, o.byte_size)
            ):
                start, length = obj.byte_start, obj.byte_size
                if (
                    start < 0
                    or length < 0
                    or start + length > size
                    or (length and start < last)
                ):
                    raise ValueError(f"Invalid object range in {name}: {obj.path_id}")
                last = max(last, start + length)
                counts[obj.type.name] += 1
                rows[obj.path_id] = [
                    obj.type.name,
                    start,
                    length,
                    hashlib.sha256(
                        memoryview(content)[start : start + length]
                    ).hexdigest(),
                ]
            banks[name] = {
                "unity_version": sf.unity_version,
                "sha256": hashlib.sha256(content).hexdigest(),
                "bytes": size,
                "objects": len(rows),
                "by_type": dict(counts.most_common()),
            }
        objects[name] = rows
    if len(banks) != 11 or not streams:
        raise ValueError("Unexpected v1.0.3 loose bank or stream set")
    summary = {
        "input_zip_sha256": "b1e05088f85beab1eb65afa9cef7d27172cc9860d17fbdf9de8f29d437088b99",
        "banks": banks,
        "streams": streams,
        "total_objects": sum(v["objects"] for v in banks.values()),
        "columns": ["type", "offset", "length", "serialized_object_sha256"],
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    (out / "objects.json.gz").write_bytes(
        gzip.compress(json.dumps(objects, separators=(",", ":")).encode(), mtime=0)
    )
    print(
        f"::notice title=Original serialized objects::{summary['total_objects']} object records hashed in {len(banks)} banks; {len(streams)} external media streams hashed separately. Raw coverage, not proof of semantic export."
    )


if __name__ == "__main__":
    catalog(*map(Path, sys.argv[1:]))
