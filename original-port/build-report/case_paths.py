"""Find case-insensitive path conflicts in the prepared Unity Assets tree. Read-only."""

import argparse
import hashlib
import re
from collections import defaultdict
from pathlib import Path


def collisions(project):
    assets = project / "Assets"
    if not assets.is_dir():
        raise ValueError("Missing Assets directory")
    groups = defaultdict(list)
    for p in assets.rglob("*"):
        if p.is_symlink():
            raise ValueError("Linked Assets entry")
        rel = p.relative_to(project).as_posix()
        groups[rel.casefold()].append(rel)
    return [
        sorted(v)
        for k, v in sorted(groups.items())
        if len(v) > 1 and not k.endswith(".meta")
    ]


def identity(project, rel):
    p = project / rel
    meta = p.with_name(p.name + ".meta").read_text()
    guid = re.search(r"^guid: ([0-9a-f]{32})$", meta, re.MULTILINE)
    if not guid:
        raise ValueError("Missing Unity GUID: " + rel)
    if p.is_dir():
        return guid[1], "directory"
    with p.open("rb") as f:
        return guid[1], hashlib.file_digest(f, "sha256").hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    a = parser.parse_args()
    groups = collisions(a.project)
    print(
        f"::notice title=Portable Unity paths::{len(groups)} case-conflicting groups in the verified project."
    )
    for group in groups:
        details = []
        for path in group:
            guid, sha = identity(a.project, path)
            details.append(f"{path} | {guid} | {sha}")
        print(
            "::notice title=Conflicting Unity assets::"
            + "%0A".join(
                t.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
                for t in details
            )
        )
