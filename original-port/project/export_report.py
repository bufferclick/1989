"""Summarise what AssetRipper actually wrote, not what Unity can execute."""

import json
import sys
from collections import Counter
from pathlib import Path


def describe(pc, project):
    version = (project / "ProjectSettings/ProjectVersion.txt").read_text().strip()
    assets = project / "Assets"
    paths = sorted(f for f in assets.rglob("*") if f.is_file())
    counts = Counter(f.suffix.lower() for f in paths)
    scenes = [str(f.relative_to(project)) for f in paths if f.suffix == ".unity"]
    levels = sorted(
        f.name
        for f in (pc / "Granny Legacy_Data").glob("level[0-9]*")
        if f.name.removeprefix("level").isdigit()
    )
    return {
        "kind": "AssetRipper Unity project data; not a runnable game",
        "project_version": version,
        "input_scene_files": levels,
        "exported_scenes": scenes,
        "asset_files_by_extension": dict(counts.most_common()),
        "assets_bytes": sum(f.stat().st_size for f in paths),
        "source_recovered": False,
        "android_build_verified": False,
    }


if __name__ == "__main__":
    root, project, out = map(Path, sys.argv[1:])
    r = describe(root, project)
    out.write_text(json.dumps(r, indent=2) + "\n")
    print(
        "::notice title=Unity project export::"
        + str(len(r["exported_scenes"]))
        + " .unity scenes for "
        + str(len(r["input_scene_files"]))
        + " input scene files; "
        + str(r["asset_files_by_extension"].get(".cs", 0))
        + " .cs files (not verified implementations); "
        + str(r["assets_bytes"])
        + " asset bytes."
    )
    print("::notice title=Exported scenes::" + ", ".join(r["exported_scenes"]))
    if not r["input_scene_files"] or len(r["exported_scenes"]) != len(
        r["input_scene_files"]
    ):
        raise SystemExit("Exported scene count does not match the release.")
