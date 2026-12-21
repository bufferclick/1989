"""Inventory a ZIP. Optionally preserve the entire pinned v1.0.3 Windows player.

No game code is executed, translated or generated. Python 3.11+.
"""

import argparse
import hashlib
import json
import struct
import sys
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath

# Reuse the extraction code's release pin, root name and path checks. Its
# historical mode name "project" means *all player files*, not a source project.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "original-port/recovery"))
import extract as release


def inventory(archive):
    with zipfile.ZipFile(archive) as z:
        files = sorted(i.filename for i in z.infolist() if not i.is_dir())
    groups = {
        "Unity project markers": [],
        "Source and build inputs": [],
        "Managed directory or Assembly-CSharp DLLs": [],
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
            groups["Managed directory or Assembly-CSharp DLLs"].append(name)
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


def windows_machine(path):
    with path.open("rb") as f:
        header = f.read(64)
        if len(header) == 64 and header[:2] == b"MZ":
            f.seek(struct.unpack_from("<I", header, 60)[0])
            if f.read(6) == b"PE\0\0\x64\x86":
                return "Windows PE x86-64"
    raise ValueError(f"Unexpected executable format: {path.name}")


def verify_copy(archive, dest):
    """Read back every copied byte, including scenes, assets and third-party DLLs."""
    members = {}
    with zipfile.ZipFile(archive) as z:
        for entry in z.infolist():
            if entry.is_dir():
                continue
            name = PurePosixPath(entry.filename).relative_to(release.ROOT).as_posix()
            path = dest / name
            if path.resolve() != path or not path.is_file():
                raise ValueError(f"Missing or linked player file: {name}")
            with z.open(entry) as source, path.open("rb") as copy:
                digest = hashlib.file_digest(source, "sha256").hexdigest()
                if hashlib.file_digest(copy, "sha256").hexdigest() != digest:
                    raise ValueError(f"Player file differs from ZIP: {name}")
            members[name] = {"bytes": entry.file_size, "sha256": digest}
    if set(members) != {
        p.relative_to(dest).as_posix()
        for p in dest.rglob("*")
        if p.is_symlink() or not p.is_dir()
    }:
        raise ValueError("Player copy contains files not in the ZIP")
    for name in ("GameAssembly.dll", release.PLUGIN):
        members[name]["format"] = windows_machine(dest / name)
    with (dest / release.METADATA).open("rb") as f:
        magic, version = struct.unpack("<II", f.read(8))
    if magic != 0xFAB11BAF:
        raise ValueError("Missing IL2CPP metadata header")
    members[release.METADATA]["format"] = f"IL2CPP metadata v{version}"
    return members


def scan(archive, report, dest=None):
    archive, report = archive.resolve(), report.resolve()
    if report == archive or report.exists():
        raise ValueError("Choose a new report file outside the player copy")
    result = inventory(archive)
    if dest is not None:
        dest = dest.resolve()
        if report.is_relative_to(dest) or dest.is_relative_to(report):
            raise ValueError("Keep the report outside the unchanged player tree")
        release.extract(
            archive, dest, "project"
        )  # refuses any other ZIP or an existing destination
        result["archive_sha256"] = release.ZIP_SHA
        result["verbatim_player"] = verify_copy(archive, dest)
    with report.open("x", encoding="utf-8") as f:
        f.write(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("report", type=Path, help="new JSON file, outside the player tree")
    cli.add_argument(
        "--preserve-player",
        type=Path,
        metavar="NEW_DIR",
        help="copy and verify all files from the exact original release; not an APK or source export",
    )
    args = cli.parse_args()
    try:
        result = scan(args.archive, args.report, args.preserve_player)
    except (ValueError, OSError, zipfile.BadZipFile) as e:
        cli.exit(1, f"Scan stopped: {e}\n")
    print(
        f"::notice title=Original ZIP::{result['count']} files inventoried. No game code executed."
    )
    for label, paths in result["groups"].items():
        sample = json.dumps(paths[:8]).replace("%", "%25")
        print(f"::notice title={label}::{len(paths)} files; first matches: {sample}")
    if "verbatim_player" in result:
        rows = result["verbatim_player"]
        print(
            f"::notice title=Unchanged player::{len(rows)} files matched the ZIP by SHA-256. No gameplay or asset edits. This is still the Windows player."
        )
        for name in sorted(release.CODE):
            print(
                f"::notice title=Original code input::{name}: {rows[name]['format']}, {rows[name]['bytes']} bytes, {rows[name]['sha256']}"
            )
