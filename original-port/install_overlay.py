"""Install the downloaded code overlay without changing original Unity .meta GUIDs.
Usage: python3 original-port/install_overlay.py ExportedProject unpacked-source-overlay
"""

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path, PurePosixPath


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def safe(root, name):
    rel = PurePosixPath(name)
    if (
        not rel.parts
        or rel.parts[0] != "Assets"
        or ".." in rel.parts
        or rel.suffix != ".cs"
        or any("\\" in x or ":" in x for x in rel.parts)
    ):
        raise ValueError(f"Unexpected script path: {name}")
    p = root.joinpath(*rel.parts)
    if p.resolve() != p or not p.is_relative_to(root):
        raise ValueError(f"Unexpected link: {name}")
    return p


def install(project, package, dry_run=False):
    project = project.resolve()
    package = package.resolve()
    if (project / "ProjectSettings/ProjectVersion.txt").read_text().splitlines()[
        0
    ] != "m_EditorVersion: 2022.3.62f2":
        raise ValueError("Wrong Unity export")
    files = json.loads((package / "changed-files.json").read_text())
    updates = []
    for name, v in files.items():
        src = safe(package / "ExportedProject", name)
        dst = safe(project, name)
        current = sha(dst)
        if not v["patched"] or sha(src) != v["patched"]:
            raise ValueError(f"Changed overlay: {name}")
        if (
            v["original_meta"] is not None
            and sha(dst.with_suffix(".cs.meta")) != v["original_meta"]
        ):
            raise ValueError(f"Different original .meta file: {name}")
        if current == v["patched"]:
            continue
        if current != v["base"] or (dst.exists() and not dst.is_file()):
            raise ValueError(f"Not the expected original script: {name}")
        updates.append((src, dst))
    if not dry_run:
        for src, dst in updates:
            dst.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dst.parent, delete=False) as temp:
                temp.write(src.read_bytes())
            try:
                os.replace(temp.name, dst)
            finally:
                Path(temp.name).unlink(missing_ok=True)
    return len(updates)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("package", type=Path)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    n = install(**vars(a))
    print(
        f"{n} verified script changes "
        + ("pending." if a.dry_run else "installed.")
        + " No original .meta files were replaced. This is not a game build."
    )
