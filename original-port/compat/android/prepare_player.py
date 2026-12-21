"""Make the private installer index and the sole allowed presentation override.

The APK carries the untouched, hash-pinned release ZIP as its game payload. The
installer verifies every file, then applies this *data-only* override. No editor
export, class restoration, asset substitution or game code generation is involved.
"""

import copy
import hashlib
import json
import sys
from pathlib import Path

import UnityPy
from UnityPy.classes import PPtr

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from inspect_pc_archive import release, scan

SETTINGS = "Granny Legacy_Data/globalgamemanagers"
OMIT = {"DVloperskylt3", "GrannyLegacyReleaseSplash"}


def splash_copy(player, output):
    source = UnityPy.load(str(player / SETTINGS)).file
    (settings,) = [
        o for o in source.objects.values() if o.type.name == "PlayerSettings"
    ]
    before = settings.read_typetree()
    wanted = copy.deepcopy(before)
    keep, removed = [], []
    for entry in before["m_SplashScreenLogos"]:
        ref = entry["logo"]
        name = None
        if ref["m_PathID"]:
            sprite = PPtr(**ref, assetsfile=source).deref()
            name = sprite.peek_name() if sprite.type.name == "Sprite" else None
        if name in OMIT:
            removed.append(name)
        else:
            keep.append(entry)  # also keep any built-in Unity logo
    if sorted(removed) != sorted(OMIT):
        raise ValueError(f"Refusing an unrecognized splash list: removed={removed}")
    wanted["m_SplashScreenLogos"] = keep
    settings.save_typetree(wanted)
    output.write_bytes(source.save())
    checked = UnityPy.load(str(output)).file
    if checked.objects.keys() != source.objects.keys():
        raise ValueError("Settings bank object set changed")
    for key, obj in checked.objects.items():
        if obj.type != source.objects[key].type:
            raise ValueError(f"Changed type of object {key}")
        if key == settings.path_id:
            if obj.read_typetree() != wanted:
                raise ValueError(
                    "Settings changed outside the two custom splash entries"
                )
        elif obj.get_raw_data() != source.objects[key].get_raw_data():
            raise ValueError(f"Changed unrelated serialized object {key}")
    print(
        f"::notice title=Presentation::Omitted {', '.join(removed)} only. Verified all {len(checked.objects)} objects; Unity logo policy unchanged."
    )


def prepare(archive, work):
    output = work / "legacy"
    output.mkdir(parents=True, exist_ok=False)
    player = work / "original"
    result = scan(archive, work / "inventory.json", player)
    rows = result["verbatim_player"]
    if (
        len(rows) != 41
        or not {
            "Granny Legacy.exe",
            "GameAssembly.dll",
            "UnityPlayer.dll",
            release.PLUGIN,
            SETTINGS,
        }
        <= rows.keys()
    ):
        raise ValueError("Incomplete v1.0.3 Windows player")
    index = "".join(
        f"{r['sha256']}\t{r['bytes']}\t{name}\n" for name, r in sorted(rows.items())
    )
    (output / "original.tsv").write_text(index, encoding="utf8")
    override = output / "presentation.bin"
    splash_copy(player, override)
    digest = hashlib.sha256(override.read_bytes()).hexdigest()
    (output / "presentation.tsv").write_text(
        f"{digest}\t{override.stat().st_size}\t{SETTINGS}\n", encoding="utf8"
    )
    print(
        f"::notice title=Windows release::{len(rows)} original files rehashed; {sum(r['bytes'] for r in rows.values())} bytes installed before presentation override"
    )
    (work / "player-check.json").write_text(
        json.dumps(
            {
                "archive_sha256": release.ZIP_SHA,
                "files": len(rows),
                "unchanged_executable_sha256": rows["Granny Legacy.exe"]["sha256"],
                "only_override": SETTINGS,
                "removed_splash_entries": sorted(OMIT),
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
