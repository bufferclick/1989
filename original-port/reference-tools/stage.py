"""Keep small original-code references; large exported assets stay in the artifact."""

import gzip
import json
import shutil
import sys
from pathlib import Path


def packed(src, dest):
    dest.write_bytes(gzip.compress(src.read_bytes(), mtime=0))


def main(native, export, dest):
    info = json.loads((native / "coverage.json").read_text())
    idx = json.loads((native / "index.json").read_text())
    g = dest / "native"
    g.mkdir(exist_ok=True, parents=True)
    assert (
        idx["input_zip_sha256"]
        == info["input_zip_sha256"]
        == "b1e05088f85beab1eb65afa9cef7d27172cc9860d17fbdf9de8f29d437088b99"
    )
    for f in [
        "index.json",
        "game-declarations.cs.txt",
        "game-outcomes.json",
        "plugin-outcomes.json",
    ]:
        packed(native / f, g / (f + ".gz"))
    for s in ["0", "1", "2", "3", "plugin"]:
        shutil.copyfile(native / s / "bodies.c.gz", g / (s + ".c.gz"))
    for name in ["coverage.json", "input-operands.json"]:
        shutil.copyfile(native / name, g / name)
    outcomes = json.loads((native / "game-outcomes.json").read_text())
    types = {t["id"]: t["type"] for t in idx["types"]}
    for k, v in outcomes.items():
        if not v["status"].startswith("pseudocode"):
            targets = [
                types[m["type_id"]] + ": " + m["declaration"]
                for m in idx["methods"]
                if m["rva"] == int(k)
            ]
            print(
                f"::notice title=Native entry needing retry::{int(k):#x}, {targets[:4]}, {v}"
            )
    p = dest / "project"
    p.mkdir(parents=True, exist_ok=True)
    for name in ["export-report.json", "tool.sha256"]:
        shutil.copyfile(export / name, p / name)
    for fname in ["PickRay.cs", "MobileFPS.cs", "Inventory.cs", "DoorRay.cs"]:
        paths = list((export / "ExportedProject").rglob(fname))
        if len(paths) != 1:
            raise ValueError(f"Expected one exported {fname}, got {len(paths)}")
        shutil.copyfile(paths[0], p / (fname + ".txt"))
    # Preserve the exact input manager and selected original script skeletons for the next port stage.
    for name in [
        "PlayerViewSettings",
        "CrouchHolder",
        "FallingHolder",
        "RayRemoveTraps",
        "ItemSpawn",
        "ItemSeedData",
        "AnimatedStuff",
        "SafeKeyResting",
        "WeightController",
        "Days",
        "PlayerStatus",
        "MainMenu",
        "ItemPresetSetup",
    ]:
        paths = list((export / "ExportedProject/Assets").rglob(name + ".cs"))
        if len(paths) == 1:
            shutil.copyfile(paths[0], p / (name + ".cs.txt"))
    settings = export / "ExportedProject/ProjectSettings/InputManager.asset"
    if settings.is_file():
        shutil.copyfile(settings, p / "InputManager.asset.txt")
    print(
        "Kept assembly declarations, per-RVA outcomes, emitted pseudocode and unmodified AssetRipper script structure; no DLLs, APK or editor project in Git."
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
