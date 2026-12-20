"""Assemble a disposable Unity Android project from three checked recovery artifacts.
Does not run Unity, download an editor, use a license, or build an APK. The
source project and both input packages remain untouched; OUT must be new.
"""

import argparse
import hashlib
import json
import re
import shutil
import struct
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
sys.path.insert(0, str(PORT))
from install_overlay import install

ABIS = {"arm64-v8a": ("arm64-cpu.txt", 183), "x86_64": ("x86_64-cpu.txt", 62)}
AAR = "partial-original-decisions.aar"
GAME_ASSEMBLY = "0f71e5b138dd1592d8bf0006a064842d765f0327f46fcb8fbf6f26a90f4dc7de"


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def readj(p):
    return json.loads(p.read_bytes())


def native_inputs(native, bindings):
    aar = native / AAR
    info = readj(native / "aar-manifest.json")
    methods = readj(native / "methods.json")
    required = {
        r["entry_point"]
        for r in bindings["methods"]
        if r["class"] in ("ItemSpawn", "DoorRay", "PickRay", "Inventory")
    }
    if (
        bindings["binary_sha256"] != GAME_ASSEMBLY
        or not required.issubset(methods)
        or not required
    ):
        raise ValueError(
            f"Missing original interaction imports: {sorted(required - methods.keys())}"
        )
    if info["sha256"] != digest(aar) or info["exports"] != len(methods):
        raise ValueError("AAR/manifest mismatch")
    with zipfile.ZipFile(aar) as z:
        expected = {f"jni/{abi}/libgranny_seed_graph.so" for abi in ABIS}
        if set(info["files"]) != expected or sorted(z.namelist()) != sorted(
            expected | {"AndroidManifest.xml"}
        ):
            raise ValueError("Unexpected AAR contents")
        for abi, (_, machine) in ABIS.items():
            key = f"jni/{abi}/libgranny_seed_graph.so"
            payload = z.read(key)
            if (
                len(payload) < 64
                or payload[:6] != b"\x7fELF\x02\x01"
                or struct.unpack_from("<HH", payload, 16) != (3, machine)
                or hashlib.sha256(payload).hexdigest() != info["files"][key]
                or payload != (native / abi / "libgranny_seed_graph.so").read_bytes()
                or set((native / abi / "exports.txt").read_text().splitlines())
                != methods.keys()
            ):
                raise ValueError(f"{abi}: wrong library, bytes or exported functions")
    comparisons = {}
    for abi, (cpu, _) in ABIS.items():
        checks = {
            k: int(n)
            for k, n in re.findall(
                r"^ORIGINAL_(\w+)_MATCH=([1-9]\d*)$",
                (native / cpu).read_text(),
                re.MULTILINE,
            )
        }
        if not {"DECISIONS", "PICKRAY", "ITEMSPAWN"}.issubset(checks):
            raise ValueError(f"{abi}: missing CPU comparison")
        comparisons[abi] = checks
    if comparisons["arm64-v8a"] != comparisons["x86_64"]:
        raise ValueError("Different architecture test sets")
    return {
        "aar_sha256": info["sha256"],
        "elf_sha256": info["files"],
        "exports": sorted(methods),
        "cpu_comparisons": comparisons,
        "verified_managed_imports_without_android_body": sorted(
            {r["entry_point"] for r in bindings["methods"] if "entry_point" in r}
            - methods.keys()
        ),
    }


def managed_pe(path):
    """A PE DLL with a CLR data directory might be a managed Unity dependency.
    This does NOT certify that its code or its own dependencies run on Android.
    """
    with path.open("rb") as f:
        dos = f.read(64)
        if len(dos) != 64 or dos[:2] != b"MZ":
            raise ValueError(f"Unrecognized executable asset: {path.name}")
        f.seek(struct.unpack_from("<I", dos, 60)[0])
        coff = f.read(24)
        if len(coff) != 24 or coff[:4] != b"PE\x00\x00":
            raise ValueError(f"Not a PE image: {path.name}")
        size = struct.unpack_from("<H", coff, 20)[0]
        opt = f.read(size)
    if len(opt) < 2 or len(opt) != size:
        raise ValueError("Incomplete PE optional header")
    start = {0x10B: 96, 0x20B: 112}.get(struct.unpack_from("<H", opt)[0])
    if start is None or len(opt) < start:
        raise ValueError("Unknown PE optional header")
    if struct.unpack_from("<I", opt, start - 4)[0] <= 14:
        return False
    if len(opt) < start + 15 * 8:
        raise ValueError("Incomplete CLR directory")
    rva, length = struct.unpack_from("<II", opt, start + 14 * 8)
    return bool(rva and length)


def require_new(path):
    if path.exists() or path.is_symlink():
        raise ValueError(f"Refusing to replace {path}")
    path.parent.mkdir(parents=True, exist_ok=True)


def prepare(project, overlay, native, out):
    if out.is_symlink():
        raise ValueError("Refusing linked output")
    project, overlay, native, out = (
        p.resolve() for p in (project, overlay, native, out)
    )
    if any(
        out.is_relative_to(p) or p.is_relative_to(out)
        for p in (project, overlay, native)
    ):
        raise ValueError("Inputs and output must be separate")
    require_new(out)
    planned = install(project, overlay, dry_run=True)
    changed = readj(overlay / "changed-files.json")
    if planned != len(changed) or not planned:
        raise ValueError("Start from the pristine project, not an older overlay")
    results = readj(overlay / "csharp-diagnostics.json")["results"]
    for label in ("pristine", "patched"):
        for image in ("Assembly-CSharp", "Assembly-CSharp-firstpass"):
            d = results[label][image]
            if not d["compiled"] or d["error_count"] or d["scripts"] <= 0:
                raise ValueError("Use an overlay that passed the source type check")
    # In particular don't pair a pre-ItemSpawn overlay with the new native dependency.
    for script in (
        "Inventory",
        "ItemSpawn",
        "ItemSeedData",
        "MobileFPS",
        "CrouchHolder",
        "PickRay",
        "DoorRay",
        "LegacyGameplayTouch",
        "LegacyPlayerPad",
    ):
        if not any(Path(k).name == script + ".cs" for k in changed):
            raise ValueError(f"Overlay does not change {script}")
    native_report = native_inputs(native, readj(overlay / "bindings.json"))
    scene = "Assets/1_Scenes/Scene.unity"
    pref = readj(PORT / "reference/project/drop-prefab.json")
    checked = {
        scene: readj(PORT / "reference/project/scene-links.json")["scene_sha256"],
        pref["asset"]: pref["sha256"],
    }
    for rel, want in checked.items():
        if digest(project / rel) != want:
            raise ValueError(f"Wrong original {rel}")
    for entry in ("Menu", "EndScene"):
        rel = f"Assets/1_Scenes/{entry}.unity"
        checked[rel] = digest(project / rel)
    excluded = {}
    managed = {}
    skip = set()
    for folder in ("Assets", "ProjectSettings", "Packages"):
        root = project / folder
        if root.is_symlink():
            raise ValueError("Linked Unity folder")
        for p in root.rglob("*"):
            if p.is_symlink():
                raise ValueError(f"Refusing linked project asset: {p}")
            if folder != "Assets" or p.suffix.lower() not in (".dll", ".exe"):
                continue
            rel = str(p.relative_to(project))
            if p.suffix.lower() == ".dll" and managed_pe(p):
                managed[rel] = digest(p)
            else:
                excluded[rel] = digest(p)
                skip.update((p, p.with_suffix(p.suffix + ".meta")))

    def ignore(folder, names):
        return {n for n in names if Path(folder) / n in skip}

    report = {
        "kind": "Partial original-code Unity Android development input; not an APK",
        "unity_version": "2022.3.62f2",
        "scene_and_drop_prefab_sha256": checked,
        "script_changes": planned,
        "overlay_manifest_sha256": digest(overlay / "changed-files.json"),
        "source_diagnostics": results,
        "native": native_report,
        "excluded_windows_players_and_native_dlls": excluded,
        "retained_clr_dlls_requiring_editor_review": managed,
        "unity_import_tested": False,
        "android_game_tested": False,
    }
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        work = Path(td) / "project"
        work.mkdir()
        for folder in ("Assets", "ProjectSettings", "Packages"):
            if (project / folder).exists():
                shutil.copytree(project / folder, work / folder, ignore=ignore)
        if (
            install(work, overlay) != planned
            or install(work, overlay, dry_run=True) != 0
        ):
            raise ValueError("Overlay reinstall mismatch")
        for src, rel in [
            (native / AAR, "Assets/Plugins/Android/" + AAR),
            (
                HERE / "OriginalPortDiagnostics.cs",
                "Assets/Editor/OriginalPortDiagnostics.cs",
            ),
            (HERE / "OPEN-PROJECT.md", "OPEN-PROJECT.md"),
        ]:
            p = work / rel
            require_new(p)
            shutil.copyfile(src, p)
        rsp = work / "Assets/csc.rsp"
        old = rsp.read_text(encoding="utf-8-sig") if rsp.exists() else ""
        if re.search(r"(?m)^\s*[-/]unsafe-\s*$", old):
            raise ValueError(
                "Export explicitly prohibits the required unsafe extern declarations"
            )
        if not re.search(r"(?m)^\s*[-/]unsafe\+?\s*$", old):
            rsp.write_text(old.rstrip() + "\n-unsafe+\n")
        report["package_manifest_present"] = (work / "Packages/manifest.json").is_file()
        report["csc_rsp_sha256"] = digest(rsp)
        for rel, want in checked.items():
            if digest(work / rel) != want:
                raise ValueError(f"Changed a referenced scene or prefab: {rel}")
        (work / "PortPreparation.json").write_text(json.dumps(report, indent=2) + "\n")
        require_new(out)
        work.rename(out)
    print(
        f"::notice title=Android Unity project input::{planned} changed scripts reinstalled; {len(native_report['exports'])} Android exports. Excluded {len(excluded)} Windows executable/native assets; retained {len(managed)} CLR DLLs for Editor review. No Editor or Android runtime was run."
    )
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("project", "overlay", "native", "out"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    prepare(**vars(a))
