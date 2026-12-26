"""Repair only the eleven Windows player compute assets in a closed prepared project.

No Unity invocation. Validate all hashes, kernels, identities and references before
writing. The original artifact and the project's Library are never modified.
"""

import argparse
import hashlib
import json
import os
import posixpath
import re
import shutil
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path("Assets/OriginalPostFXShaders")
OLD = Path("Assets/ComputeShader")
PACKAGE = "Packages/com.unity.postprocessing/PostProcessing/Shaders/"
INCLUDE = re.compile(rb'(?m)^(\s*#\s*include\s*")([^"\r\n]+)(")')
KERNEL = re.compile(rb"(?m)^\s*#\s*pragma\s+kernel\s+(\w+)")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sources(manifest):
    """Stage the pinned source; only package-absolute include operands change."""
    files = {}
    dependencies = {}
    for name, digest in manifest["source_sha256"].items():
        data = (HERE / "upstream" / name).read_bytes()
        if sha(data) != digest:
            raise ValueError(f"Wrong upstream shader/header: {name}")
        deps = set()

        def include(m, name=name, deps=deps):
            inc = m[2].decode("ascii")
            folder = posixpath.dirname(name)
            if inc.startswith(PACKAGE):
                dep = inc.removeprefix(PACKAGE)
                inc = posixpath.relpath(dep, folder or ".")
            else:
                dep = posixpath.normpath(posixpath.join(folder, inc))
            if dep not in manifest["source_sha256"]:
                raise ValueError(f"Unresolved include in {name}: {inc}")
            deps.add(dep)
            return m[1] + inc.encode("ascii") + m[3]

        files[name] = INCLUDE.sub(include, data)
        dependencies[name] = deps
    pending = [v["source"] for v in manifest["inputs"].values()]
    reached = set()
    while pending:
        n = pending.pop()
        if n not in reached:
            reached.add(n)
            pending.extend(dependencies[n])
    if reached != files.keys():
        raise ValueError("Shader include closure differs from pinned sources")
    for name, v in manifest["inputs"].items():
        kernels = {s.decode() for s in KERNEL.findall(files[v["source"]])}
        if kernels != set(v["kernels"]) or not kernels:
            raise ValueError(f"Kernel mismatch for {name}")
    return files


def guid(meta):
    ids = re.findall(rb"(?m)^guid: ([a-f0-9]{32})\r?$", meta)
    if len(ids) != 1:
        raise ValueError("Expected one Unity GUID in .meta")
    return ids[0].decode("ascii")


def compute_meta(original, expected):
    if guid(original) != expected:
        raise ValueError("Original asset GUID changed")
    # Do not reuse a NativeFormatImporter for a .compute source. The source
    # importer will create class 72, local file ID 7200000, under the same GUID.
    if re.search(rb"(?m)^  externalObjects:(?! \{\}\r?$)", original):
        raise ValueError("Unexpected external object remap in exported shader .meta")
    out = f"fileFormatVersion: 2\nguid: {expected}\nComputeShaderImporter:\n  externalObjects: {{}}\n  preprocessorOverride: 0\n".encode()
    for field in (b"userData", b"assetBundleName", b"assetBundleVariant"):
        m = re.search(rb"(?m)^  " + field + rb":([^\n\r]*)", original)
        value = m[1].strip() if m else b""
        if value in {b"|", b">"}:
            raise ValueError("Unsupported multiline importer value")
        out += b"  " + field + b":" + (b" " + value if value else b"") + b"\n"
    return out


def ref_plan(project, ids, *, repaired):
    """Native-format .asset PPtrs use type 2; an imported source PPtr uses type 3.
    Leave all other fileIDs, GUIDs and bytes alone, including serialized scene logic.
    """
    alternatives = b"|".join(s.encode() for s in sorted(ids))
    needle = re.compile(rb"\bguid:\s*(" + alternatives + rb")\b")
    ref = re.compile(
        rb"(\bfileID:\s*(-?\d+)[,\s]+guid:\s*("
        + alternatives
        + rb")[,\s]+type:\s*)(\d+)\b"
    )
    counts = Counter()
    changes = {}
    for root in ("Assets", "Packages", "ProjectSettings"):
        for p in (project / root).rglob("*"):
            if p.is_symlink():
                raise ValueError(f"Linked project entry: {p}")
            if (
                not p.is_file()
                or p.is_relative_to(project / OLD)
                or p.is_relative_to(project / ROOT)
            ):
                continue
            with p.open("rb") as f:
                prefix = f.read(64)
                if not prefix.startswith((b"%YAML", b"fileFormatVersion:")):
                    continue
                data = prefix + f.read()
            if b"guid:" not in data:
                continue
            found = Counter(m[1] for m in needle.finditer(data))
            if not found:
                continue
            seen = Counter()

            def replace(m, p=p, seen=seen):
                if m[2] != b"7200000" or m[4] not in (
                    [b"3"] if repaired else [b"2", b"3"]
                ):
                    raise ValueError(
                        f"Unexpected compute reference in {p.relative_to(project)}"
                    )
                seen[m[3]] += 1
                return m[1] + b"3"

            new = ref.sub(replace, data)
            if found != seen:
                raise ValueError(f"Unrecognized reference in {p.relative_to(project)}")
            counts.update({k.decode(): n for k, n in seen.items()})
            if new != data:
                changes[p] = new
    if set(counts) != ids:
        raise ValueError("Not all exported compute shaders have a serialized consumer")
    return counts, changes


def check_tree(project, manifest, files):
    for n, data in files.items():
        p = project / ROOT / n
        if p.read_bytes() != data:
            raise ValueError(f"Changed installed shader/include: {n}")
    for name, v in manifest["inputs"].items():
        meta = (project / ROOT / (v["source"] + ".meta")).read_bytes()
        if guid(meta) != v["guid"] or b"\nComputeShaderImporter:\n" not in meta:
            raise ValueError(f"Unexpected compute importer: {name}")
        src = project / OLD / (name + ".asset")
        if src.exists() or src.with_suffix(".asset.meta").exists():
            raise ValueError(f"Duplicate compute GUID: {name}")


def repair(project, *, verify=False):
    project = project.resolve()
    if (
        not (project / "PortPreparation.json").is_file()
        or (project / "Temp/UnityLockfile").exists()
        or (project / "ProjectSettings/ProjectVersion.txt").read_text().splitlines()[0]
        != "m_EditorVersion: 2022.3.62f2"
    ):
        raise ValueError("Use a closed, prepared Unity 2022.3.62f2 project copy")
    manifest = json.loads((HERE / "manifest.json").read_bytes())
    files = sources(manifest)
    specs = manifest["inputs"]
    ids = {v["guid"] for v in specs.values()}
    dst = project / ROOT
    old = project / OLD
    if any(p.is_symlink() for p in (project / "Assets", dst, old)):
        raise ValueError("Linked shader directory")
    if dst.exists() or verify:
        check_tree(project, manifest, files)
        counts, _ = ref_plan(project, ids, repaired=True)
        return counts
    if {p.stem for p in old.glob("*.asset")} != specs.keys():
        raise ValueError("Unexpected exported compute shader set")
    originals = []
    injected = {}
    for name, v in specs.items():
        p = old / (name + ".asset")
        m = p.with_suffix(".asset.meta")
        data = p.read_bytes()
        if (
            sha(data) != v["export_sha256"]
            or not re.search(rb"(?m)^--- !u!72 &7200000\r?$", data)
            or set(re.findall(rb"(?m)^      name: (\w+)\r?$", data))
            != {k.encode() for k in v["kernels"]}
        ):
            raise ValueError(f"Wrong exported shader or kernels: {name}")
        injected[v["source"] + ".meta"] = compute_meta(m.read_bytes(), v["guid"])
        originals.extend((p, m))
    counts, changes = ref_plan(project, ids, repaired=False)
    # Prepare outside Assets; retain all original bytes and use atomic renames for rollback.
    with tempfile.TemporaryDirectory(dir=project) as tmp:
        work = Path(tmp)
        new = work / "new"
        new.mkdir()
        saved = work / "backup"
        saved.mkdir()
        for name, data in (
            files
            | injected
            | {"LICENSE.md": (HERE / "upstream/LICENSE.md").read_bytes()}
        ).items():
            out = new / name
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
        backed = []
        installed = False
        try:
            for i, p in enumerate([*originals, *changes]):
                b = saved / str(i)
                os.replace(p, b)
                backed.append((b, p))
                if p in changes:
                    p.write_bytes(changes[p])
            new.rename(dst)
            installed = True
            check_tree(project, manifest, files)
        except BaseException:
            if installed:
                shutil.rmtree(dst)
            for b, p in reversed(backed):
                os.replace(b, p)
            raise
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    counts = repair(args.project, verify=args.verify)
    print(
        f"::notice title=Post-processing source repair::{len(counts)} original compute shader GUIDs, 47 matching kernel names, {sum(counts.values())} serialized references. No Unity build."
    )
