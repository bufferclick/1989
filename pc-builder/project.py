"""Import the case-repaired, hash-pinned ZIP once; never replace a user's working project."""

import contextlib
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PureWindowsPath

from support import UNITY


def digest(p, check=lambda: None):
    h = hashlib.sha256()
    with p.open("rb") as f:
        while block := f.read(4 * 1024 * 1024):
            check()
            h.update(block)
    return h.hexdigest()


@contextlib.contextmanager
def exclusive(work):
    # An OS lock is released on process exit; a stale marker cannot block a later retry.
    with (work / "builder.lock").open("a+b") as f:
        if not f.tell():
            f.write(b"0")
            f.flush()
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            raise RuntimeError("Another builder is using this workspace.") from e
        yield


def safe_members(z):
    entries = z.infolist()
    seen = {}
    total = 0
    if len(entries) > 60000:
        raise ValueError("Unexpected project ZIP entry count")
    for i in entries:
        n = i.filename.rstrip("/")
        parts = n.split("/")
        if (
            not n
            or "\\" in n
            or any(
                p in ("", ".", "..")
                or re.search(r'[<>:"|?*\x00-\x1f]', p)
                or p.endswith((".", " "))
                or PureWindowsPath(p).is_reserved()
                for p in parts
            )
            or (i.external_attr >> 16) & 0o170000 == stat.S_IFLNK
            or i.flag_bits & 1
        ):
            raise ValueError(f"Unsupported Windows ZIP entry: {n}")
        for j in range(1, len(parts) + 1):
            path = "/".join(parts[:j])
            key = path.casefold()
            kind = "dir" if j < len(parts) or i.is_dir() else "file"
            old = seen.get(key)
            if old and (old != (path, kind) or kind == "file"):
                raise ValueError(f"Conflicting Windows ZIP entry: {n}")
            seen[key] = (path, kind)
        total += i.file_size
    if total > 12 * 1024**3:
        raise ValueError("Unexpected project size")
    return entries, total


def validate(p):
    if (
        f"m_EditorVersion: {UNITY}"
        not in (p / "ProjectSettings/ProjectVersion.txt")
        .read_text(encoding="utf-8-sig")
        .splitlines()
    ):
        raise ValueError("Wrong Unity project version")
    for rel in (
        "PortPreparation.json",
        "Assets/Editor/BuffersPcBuild.cs",
        "Assets/Editor/OriginalPortCIBuild.cs",
        "Assets/Editor/OriginalPortDiagnostics.cs",
        "Assets/Plugins/Android/partial-original-decisions.aar",
        "Diagnostics/case-paths.json",
    ):
        if not (p / rel).is_file():
            raise ValueError("Missing required project input: " + rel)
    rows = json.loads((p / "Diagnostics/case-paths.json").read_bytes())["assets"]
    if len(rows) != 6 or any(not (p / r["path"]).is_file() for r in rows):
        raise ValueError("Missing case-repaired assets")
    if len(list((p / "Assets/OriginalPostFXShaders").rglob("*.compute"))) != 11:
        raise ValueError("Expected eleven repaired compute sources")


def project_path(work, spec):
    return work / ("Project-" + spec["sha256"][:12])


def has_import_cache(work, spec):
    """Require the matching project and a nonempty Unity asset database, not just a folder."""
    p = project_path(work, spec)
    try:
        return (
            json.loads((p / ".buffers-input.json").read_bytes()) == spec
            and (p / "Library/ArtifactDB").is_file()
            and (p / "Library/ArtifactDB").stat().st_size > 0
            and (p / "Library/Artifacts").is_dir()
        )
    except (OSError, ValueError):
        return False


def open_project(work, spec, local_zip, download, report, check, *, reuse_only=False):
    sha = spec["sha256"]
    dst = project_path(work, spec)
    stamp = ".buffers-input.json"
    if dst.exists():
        if (
            not (dst / stamp).is_file()
            or json.loads((dst / stamp).read_bytes()) != spec
        ):
            raise ValueError(
                "Unrecognized project folder; choose a new workspace. Nothing was replaced."
            )
        validate(dst)
        report.line(
            "Reusing the local project. No download; any valid Library/Bee outputs stay in place."
        )
        return dst
    if reuse_only:
        raise RuntimeError(
            "The cached project is no longer here. Stopped before downloading or importing a new copy."
        )
    archive = local_zip or work / f"buffers-pc-project-{sha[:12]}.zip"
    if not archive.is_file():
        if local_zip:
            raise FileNotFoundError(
                "The selected Windows-ready project ZIP does not exist."
            )
        report.line(
            "Downloading the original Windows-ready project once (about 1.6 GB)."
        )
        with tempfile.TemporaryDirectory(dir=work, prefix="download-") as tmp:
            part = Path(tmp) / "project.zip"
            download(part)
            if digest(part, check) != sha:
                raise ValueError("Downloaded ZIP SHA-256 mismatch; not extracted.")
            part.rename(archive)
    elif digest(archive, check) != sha:
        raise ValueError(
            "Project ZIP SHA-256 mismatch. Select the Windows-ready ZIP listed in the builder documentation."
        )
    report.line("Project ZIP SHA-256 verified: " + sha)
    with (
        tempfile.TemporaryDirectory(dir=work, prefix="prepare-") as tmp,
        zipfile.ZipFile(archive) as z,
    ):
        root = Path(tmp) / "project"
        root.mkdir()
        entries, total = safe_members(z)
        if shutil.disk_usage(work).free < total + 2 * 1024**3:
            raise OSError("Not enough space to extract the project.")
        for index, i in enumerate(entries):
            check()
            out = root / i.filename
            if i.is_dir():
                out.mkdir(parents=True, exist_ok=True)
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(i) as f, out.open("xb") as dest:
                while data := f.read(1024 * 1024):
                    check()
                    dest.write(data)
            if index % 1000 == 0:
                report.line(f"Extracted {index:,} / {len(entries):,} entries")
        validate(root)
        (root / stamp).write_text(json.dumps(spec), encoding="utf-8")
        root.rename(dst)
    return dst
