"""Package only the changed original scripts, with before/after hashes and GUIDs."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(project):
    return {
        str(p.relative_to(project)): {
            "sha256": digest(p),
            "meta_sha256": digest(p.with_suffix(".cs.meta"))
            if p.with_suffix(".cs.meta").is_file()
            else None,
        }
        for p in sorted((project / "Assets").rglob("*.cs"))
    }


def pack(project, base, out):
    before = json.loads(base.read_text())
    after = snapshot(project)
    changed = {}
    if before.keys() - after.keys():
        raise ValueError("A script was removed")
    for name, attrs in after.items():
        old = before.get(name, {"sha256": None, "meta_sha256": None})
        if old == attrs:
            continue
        if attrs["meta_sha256"] != old["meta_sha256"]:
            raise ValueError("An original script GUID changed")
        target = out / "ExportedProject" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(project / name, target)
        changed[name] = {
            "base": old["sha256"],
            "patched": attrs["sha256"],
            "original_meta": attrs["meta_sha256"],
        }
    (out / "changed-files.json").write_text(json.dumps(changed, indent=1) + "\n")
    (out / "README.txt").write_text(
        "Partial original v1.0.3 Unity code restoration, not a playable game or APK.\nApply only to a fresh copy of the AssetRipper project from the paired run. Merge ExportedProject/ on top, preserving the original .meta files. changed-files.json identifies exact inputs and outputs. Inventory uses the separately tested, partial libgranny_seed_graph.so. Do not ship or release this project as a game.\n"
    )
    print(
        f"::notice title=Original port source overlay::{len(changed)} added/changed scripts against the actual exported project; original script .meta files unchanged. Not a runnable APK."
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("out", nargs="?", type=Path)
    a = cli.parse_args()
    if a.out:
        pack(a.project, a.baseline, a.out)
    else:
        a.baseline.write_text(json.dumps(snapshot(a.project)))
