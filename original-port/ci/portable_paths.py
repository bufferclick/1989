"""Relocate the three known Linux-export path conflicts in a fresh build copy.
Never change asset or .meta contents, names, scripts, Resources keys or scene data.
"""

import argparse
import json
import mmap
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build-report"))
from case_paths import collisions, identity

# Assets, distinct GUIDs and content hashes from the audited prepared artifact, run 50623909605.
PINS = {
    "Assets/AnimationClip/Run.anim": (
        "7703653ae628b044f81ea065480129d7",
        "2c073dee4254e1322523b6348093f52be406bf64aaff625ab27b8874628545c3",
    ),
    "Assets/AnimationClip/run.anim": (
        "a3583a0c546426f4bb98070f72c11c5b",
        "b19d2abc901c55a97e99362a1ae650d8b3a99c2013c6e513a93fa7c8de019f9f",
    ),
    "Assets/AnimationClip/Shoot.anim": (
        "7851d01ca26630444b2cbe4fd2789e5f",
        "37bac0aba3df2bb355e02c2c67afbb96e4a62caceba322c11653c258f54ed71b",
    ),
    "Assets/AnimationClip/shoot.anim": (
        "c6d9b0038c27dc24bae90ba9ad37f6f3",
        "f1361d351f831d7ff14cf45e95cdcb762eaab92fc18a5c1cc1e01f697293867e",
    ),
    "Assets/Mesh/BackYard.asset": (
        "3e32446a7d2caf8458273beb46722dda",
        "39b926336c4057cf36c501f227989a20bf86d50c90d48beb19bb743aa6b40e98",
    ),
    "Assets/Mesh/Backyard.asset": (
        "4843ecc801a110543b198d8d86db9545",
        "2db8894edbe5d0eb08069e339e9e53dd77141b45c00b5e8e67fe5537f07e4ff8",
    ),
}
RELOCATE = {
    "Assets/AnimationClip/run.anim",
    "Assets/AnimationClip/shoot.anim",
    "Assets/Mesh/Backyard.asset",
}


def fix(project, pins=PINS, relocate=RELOCATE):
    report = project / "Diagnostics/case-paths.json"
    if (
        (project / "Library").exists()
        or report.exists()
        or not (project / "PortPreparation.json").is_file()
    ):
        raise ValueError(
            "Use a newly extracted, unopened, disposable PreparedProject on a case-sensitive file system"
        )
    groups = collisions(project)
    if sorted(x for group in groups for x in group) != sorted(pins):
        raise ValueError(
            "Unexpected set of colliding assets; do not guess which files to move"
        )
    dest = {
        rel: (Path(rel).parent / "OriginalCaseDistinct" / Path(rel).name).as_posix()
        if rel in relocate
        else rel
        for rel in pins
    }
    for rel, pin in pins.items():
        if identity(project, rel) != pin:
            raise ValueError(f"Unexpected GUID or asset bytes: {rel}")
        if rel in relocate and (project / dest[rel]).parent.exists():
            raise ValueError("Case-relocation destination must not already exist")
    # Serialized Unity references use GUID/fileID. Refuse a direct full-path reference
    # in the original project rather than silently breaking a path-based consumer.
    spellings = {
        s.encode(enc)
        for rel in relocate
        for s in (rel, rel.replace("/", "\\"))
        for enc in ("utf-8", "utf-16le")
    }
    pattern = re.compile(b"|".join(re.escape(s) for s in spellings))
    for root in ("Assets", "Packages", "ProjectSettings"):
        for p in (project / root).rglob("*"):
            if p.is_file() and p.stat().st_size:
                with (
                    p.open("rb") as f,
                    mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data,
                ):
                    if pattern.search(data):
                        raise ValueError(
                            f"Found a literal old asset path in {p.relative_to(project)}; review before relocating"
                        )
    for rel in sorted(relocate):
        src = project / rel
        dst = project / dest[rel]
        dst.parent.mkdir(exist_ok=True)
        src.rename(dst)
        src.with_suffix(src.suffix + ".meta").rename(
            dst.with_suffix(dst.suffix + ".meta")
        )
    if collisions(project) or any(
        identity(project, dest[k]) != v for k, v in pins.items()
    ):
        raise ValueError("Relocation did not preserve six distinct assets and GUIDs")
    rows = [
        {"guid": v[0], "path": dest[k], "original": k, "sha256": v[1]}
        for k, v in pins.items()
    ]
    report.parent.mkdir(exist_ok=True)
    report.write_text(json.dumps({"assets": rows}, indent=2) + "\n")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    a = parser.parse_args()
    rows = fix(a.project)
    print(
        f"::notice title=Portable build copy::Separated three case-only path pairs; preserved {len(rows)} asset basenames, file hashes and original GUIDs."
    )
