"""Search all shipped serialized image banks for additional control artwork.
Names are leads only; do not replace a text-only HUD action with an unbound image.
"""

import gzip
import json
import re
import sys
from pathlib import Path

import UnityPy


def search(data, out):
    files = [
        p
        for p in data.rglob("*")
        if p.is_file()
        and (
            p.suffix == ".assets"
            or re.fullmatch("level[0-9]+", p.name)
            or p.name
            in ("unity_builtin_extra", "unity default resources", "globalgamemanagers")
        )
    ]
    images = []
    by_bank = {}
    candidate = re.compile(
        r"(drop|shoot|spray|fire|remote|use).{0,18}(button|control|touch|text|icon)|(button|control|touch|text|icon).{0,18}(drop|shoot|spray|fire|remote|use)",
        re.IGNORECASE,
    )
    for bank in sorted(files):
        f = UnityPy.load(str(bank)).file
        rows = [
            {
                "file": str(bank.relative_to(data)),
                "id": o.path_id,
                "type": o.type.name,
                "name": o.peek_name() or "",
            }
            for o in f.objects.values()
            if o.type.name in ("Texture2D", "Sprite")
        ]
        by_bank[str(bank.relative_to(data))] = len(rows)
        images.extend(rows)
    if not images:
        raise ValueError("No images indexed")
    matches = [r for r in images if candidate.search(r["name"])]
    (out / "image-banks.json.gz").write_bytes(
        gzip.compress(json.dumps(images, separators=(",", ":")).encode(), mtime=0)
    )
    (out / "art-search.json").write_text(
        json.dumps(
            {
                "banks": by_bank,
                "image_objects": len(images),
                "text_button_name_candidates": matches,
                "assigned_visuals": "See hud.json targetGraphic, not filename search results.",
            },
            indent=1,
        )
        + "\n"
    )
    print(
        f"::notice title=Release image search::{len(images)} Sprite/Texture2D records across {len(files)} serialized files. {len(matches)} filename leads for the text-only actions, not verified bindings."
    )


if __name__ == "__main__":
    search(*map(Path, sys.argv[1:]))
