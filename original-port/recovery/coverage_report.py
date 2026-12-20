"""Account for every planned native entry point; a completed pass is not a port."""

import argparse
import gzip
import json
import re
from collections import Counter
from pathlib import Path

from plan import SHARDS


def verify(expected, shards):
    rows = {}
    for shard in shards:
        with gzip.open(shard / "bodies.c.gz", "rt") as src:
            emitted = [
                int(m[1], 16)
                for s in src
                if (m := re.match(r"^/\* PC RVA 0x([0-9a-f]+) \|", s))
            ]
        success = set()
        for line in (shard / "entries.tsv").read_text().splitlines():
            key, status, reason = line.split("\t", 2)
            rva = int(key, 16)
            if rva in rows:
                raise ValueError(f"Duplicate entry: {key}")
            rows[rva] = {"status": status, **({"reason": reason} if reason else {})}
            if status in ("pseudocode", "pseudocode-warning"):
                success.add(rva)
            elif status not in ("no-function", "no-pseudocode", "error"):
                raise ValueError(f"Unknown outcome: {status}")
        if len(emitted) != len(success) or set(emitted) != success:
            raise ValueError(f"Emitted bodies disagree with {shard} ledger")
    if set(rows) != set(expected):
        raise ValueError("Native ledger and input manifest differ")
    return dict(sorted(rows.items()))


def report(folder):
    index = json.loads((folder / "index.json").read_text())
    summaries = {}
    for name, expected, shards in [
        ("game", index["game_rvas"], map(str, range(SHARDS))),
        ("plugin", index["plugin_rvas"], ["plugin"]),
    ]:
        rows = verify(expected, [folder / s for s in shards])
        counts = Counter(v["status"] for v in rows.values())
        summaries[name] = {"distinct_entries": len(rows), "outcomes": dict(counts)}
        (folder / (name + "-outcomes.json")).write_text(
            json.dumps(rows, indent=1) + "\n"
        )
        print(
            f"::notice title={name} native pass::{len(rows)} distinct entries accounted for: {dict(counts)}. Pseudocode is not runnable source."
        )
    methods = index["methods"]
    unmapped = sum(
        m["rva"] <= 0 and not any(g["rva"] > 0 for g in m["instantiations"])
        for m in methods
    )
    summaries.update(
        game_types=len(index["types"]),
        game_declarations=len(methods),
        no_mapped_body=unmapped,
        plugin_export_names=sum(len(x) for x in index["plugin_exports"].values()),
        input_zip_sha256=index["input_zip_sha256"],
    )
    by_image = {}
    for im in (i["name"] for i in index["images"] if i["target"]):
        ids = {t["id"] for t in index["types"] if t["image"] == im}
        by_image[im] = {
            "types": len(ids),
            "declarations": sum(m["type_id"] in ids for m in methods),
        }
    summaries["by_assembly"] = by_image
    (folder / "coverage.json").write_text(json.dumps(summaries, indent=2) + "\n")
    print(
        f"::notice title=Method declarations::{len(methods)} total; {unmapped} have no mapped body or mapped instantiation."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    report(p.parse_args().folder)
