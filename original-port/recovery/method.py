"""Look up version-pinned game declarations, aliases, annotated operands and recovered C by name or PC RVA."""

import argparse
import gzip
import json
import re
from collections import defaultdict
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / "reference/native"
HEADER = re.compile(r"^/\* PC RVA (0x[0-9a-f]+) \| [^\n]+? \*/\n", re.MULTILINE)


def lookup(query, ref=REF):
    index = json.loads(gzip.decompress((ref / "index.json.gz").read_bytes()))
    classes = {r["id"]: r for r in index["types"]}
    groups = defaultdict(list)
    for row in index["methods"]:
        owner = classes[row["type_id"]]
        groups[row["rva"]].append((owner["image"], owner["type"], row["declaration"]))
    prefix = query.rpartition(".")
    by_addr = int(query, 16) if re.fullmatch(r"0x[0-9a-fA-F]+", query) else None
    todo = {
        k: v
        for k, v in groups.items()
        if k > 0
        and (
            k == by_addr
            if by_addr is not None
            else any(
                prefix[0] == n
                and re.search(
                    r"(?<!\w)" + re.escape(prefix[2]) + r"(?:<[^>]*>)?\(", sig
                )
                for _, n, sig in v
            )
        )
    }
    if not todo:
        raise ValueError(f"No mapped game method matching {query!r}")
    ledger = json.loads(
        gzip.decompress((ref / "player-operands.json.gz").read_bytes())
    )["methods"]
    for i in range(4):
        with gzip.open(ref / f"{i}.c.gz", "rt") as f:
            text = f.read()
        headers = list(HEADER.finditer(text))
        for k, h in enumerate(headers):
            a = int(h[1], 16)
            if a not in todo:
                continue
            end = headers[k + 1].start() if k + 1 < len(headers) else len(text)
            yield {
                "rva": h[1],
                "declarations": todo[a],
                "operands": ledger.get(h[1], {}),
                "pseudocode": text[h.start() : end].rstrip(),
            }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("method", help="e.g. PickRay.ResolveInteraction or 0x3d6540")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        results = list(lookup(args.method))
    except ValueError as e:
        p.exit(2, f"{e}\n")
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for result in results:
            for image, owner, decl in result["declarations"]:
                print(f"{image} | {owner}: {decl}")
            for r, value in result["operands"].get("refs", {}).items():
                print(f"{r}: {value['kind']} = {value['value']!r}")
            print(result["pseudocode"])
