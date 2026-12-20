"""Inventory the original ZIP without extracting or executing the game.

Usage: python3 tools/inspect_pc_archive.py RELEASE.zip INVENTORY.json
The inventory distinguishes possible source inputs from a compiled player.
"""

import json
import sys
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath


def inventory(archive):
    with zipfile.ZipFile(archive) as z:
        files = sorted(i.filename for i in z.infolist() if not i.is_dir())
    groups = {
        "Unity project markers": [],
        "Source and build inputs": [],
        "Managed assemblies": [],
        "Compiled game and Unity runtime": [],
        "Debug symbols": [],
        "Nested archives": [],
    }
    for name in files:
        path = PurePosixPath(name.replace("\\", "/").lower())
        if path.as_posix().endswith(
            ("projectsettings/projectversion.txt", "packages/manifest.json")
        ) or path.suffix in {".unity", ".asmdef"}:
            groups["Unity project markers"].append(name)
        if path.suffix in {
            ".cs",
            ".csproj",
            ".rs",
            ".c",
            ".cc",
            ".cpp",
            ".cxx",
            ".h",
            ".hh",
            ".hpp",
            ".hxx",
            ".sln",
            ".vcxproj",
            ".fs",
            ".il",
            ".asm",
            ".s",
            ".java",
            ".kt",
            ".lua",
        } or path.name in {"cargo.toml", "cmakelists.txt"}:
            groups["Source and build inputs"].append(name)
        if (
            "managed" in path.parts
            and path.suffix == ".dll"
            or path.name.startswith("assembly-csharp")
            and path.suffix == ".dll"
        ):
            groups["Managed assemblies"].append(name)
        if path.name in {
            "gameassembly.dll",
            "unityplayer.dll",
            "global-metadata.dat",
            "granny_seed_graph.dll",
            "libil2cpp.so",
            "libunity.so",
        } or path.suffix in {".apk", ".aab"}:
            groups["Compiled game and Unity runtime"].append(name)
        if path.suffix in {".pdb", ".mdb"}:
            groups["Debug symbols"].append(name)
        if path.suffix in {
            ".zip",
            ".7z",
            ".rar",
            ".tar",
            ".tgz",
            ".gz",
            ".bz2",
            ".xz",
            ".unitypackage",
        }:
            groups["Nested archives"].append(name)
    return {
        "count": len(files),
        "groups": groups,
        "extensions": dict(Counter(PurePosixPath(n).suffix.lower() for n in files)),
        "files": files,
    }


if __name__ == "__main__":
    result = inventory(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2) + "\n")
    print(
        f"::notice title=Original ZIP::{result['count']} files inspected; no files extracted or executed."
    )
    for label, paths in result["groups"].items():
        sample = json.dumps(paths[:8]).replace("%", "%25")
        print(f"::notice title={label}::{len(paths)} files; first matches: {sample}")
