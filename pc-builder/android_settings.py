"""Repair the Android settings of the closed, prepared diagnostic project.

Work on the inputs Unity reads, not on generated launcher/build.gradle or Library.
Edit only specific serialized scalar values; don't deserialize/rewrite an entire
Unity YAML document (GUIDs, local IDs, line endings and unrelated edits matter).
"""

import argparse
import os
import re
import tempfile
from pathlib import Path

SETTINGS = "ProjectSettings/ProjectSettings.asset"
CURSOR = "Assets/Texture2D/MousePointer2.png"
CURSOR_GUID = b"0a0aa825ed9e4c94f9ccccc97dea69b2"
CURSOR_REF = b"  defaultCursor: {fileID: 2800000, guid: " + CURSOR_GUID + b", type: 3}"
PLATFORM = re.compile(
    rb"^    buildTarget: (\w+)[ \t]*\r?\n(?:^    [^\n]*(?:\n|\Z))*", re.MULTILINE
)


def _scalar(data, field):
    # Include indentation in the key: top-level and platform-specific textureFormat
    # are different settings. Reject malformed or duplicate fields, never guess.
    key = re.escape(field) + rb":"
    m = re.search(b"^" + key + rb"[ \t]+(-?[0-9]{1,10})[ \t]*\r?$", data, re.MULTILINE)
    if not m or len(re.findall(b"^" + key, data, re.MULTILINE)) != 1:
        raise ValueError(
            "Missing or ambiguous Unity setting: " + field.decode().strip()
        )
    return m


def _replace(data, field, value):
    m = _scalar(data, field)
    return data[: m.start(1)] + str(value).encode() + data[m.end(1) :]


def _cursor_import(meta):
    lines = meta.splitlines()
    if (
        lines.count(b"guid: " + CURSOR_GUID) != 1
        or lines.count(b"TextureImporter:") != 1
    ):
        raise ValueError(
            "Default cursor import does not match the prepared texture GUID/importer"
        )
    # Unity 2022.3 TextureImporterType.Cursor=7; RGBA32=4; Uncompressed=0.
    if int(_scalar(meta, b"  textureType")[1]) not in (0, 7):
        raise ValueError("Custom cursor importer type; refusing to overwrite it")
    for field, value in [
        (b"  textureType", 7),
        (b"  isReadable", 1),
        (b"  alphaIsTransparency", 1),
        (b"    enableMipMap", 0),
    ]:
        meta = _replace(meta, field, value)
    head, sep, platforms = meta.partition(b"\n  platformSettings:")
    if (
        not sep
        or sum(m[1] == b"DefaultTexturePlatform" for m in PLATFORM.finditer(platforms))
        != 1
    ):
        raise ValueError("Unrecognized default cursor platform settings")

    def rgba(m):
        block = m[0]
        if m[1] == b"DefaultTexturePlatform" or (
            m[1] == b"Android" and int(_scalar(block, b"    overridden")[1])
        ):
            block = _replace(block, b"    textureFormat", 4)
            block = _replace(block, b"    textureCompression", 0)
        return block

    return head + sep + PLATFORM.sub(rgba, platforms)


def _read(project, relative):
    p = project / relative
    if p.resolve() != p or not p.is_file() or p.stat().st_size > 4 * 1024**2:
        raise ValueError("Missing, linked or unexpected project input: " + relative)
    return p.read_bytes()


def repair(project, *, minimum_code=1):
    project = project.resolve()
    lock = project / "Temp/UnityLockfile"
    if (
        lock.exists()
        or not (project / "PortPreparation.json").is_file()
        or b"m_EditorVersion: 2022.3.62f2"
        not in _read(project, "ProjectSettings/ProjectVersion.txt")
        .removeprefix(b"\xef\xbb\xbf")
        .splitlines()
    ):
        raise ValueError(
            "Close the Unity Editor and use the prepared 2022.3.62f2 project. Keep Library/Bee."
        )
    data = _read(project, SETTINGS)
    if data.splitlines().count(b"PlayerSettings:") != 1:
        raise ValueError("Not a Unity PlayerSettings document")
    code = int(_scalar(data, b"  AndroidBundleVersionCode")[1])
    if not -(2**31) <= code < 2**31:
        raise ValueError("Android versionCode is out of integer range")
    # Never downgrade or bump an already valid version on a retry.
    target = max(code, minimum_code)
    plan = {}
    if code != target:
        plan[SETTINGS] = (data, _replace(data, b"  AndroidBundleVersionCode", target))
    cursor = "not selected; unchanged"
    if CURSOR_REF in data.splitlines():
        rel = CURSOR + ".meta"
        original = _read(project, rel)
        fixed = _cursor_import(original)
        cursor = "already configured"
        if fixed != original:
            plan[rel] = (original, fixed)
            cursor = "corrected"
    if plan:
        # All inputs validated before the first write. Stage outside importer folders;
        # repeat after interruption safely, without installing a fresh project/ZIP.
        with tempfile.TemporaryDirectory(prefix="buffers-settings-", dir=project) as td:
            for rel, (original, fixed) in plan.items():
                staged = Path(td) / Path(rel).name
                staged.write_bytes(fixed)
                if lock.exists() or _read(project, rel) != original:
                    raise RuntimeError(
                        "Project opened or settings changed during repair; stop and retry with the Editor closed."
                    )
                os.replace(staged, project / rel)
    return {"previousVersionCode": code, "versionCode": target, "cursorImport": cursor}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    print(repair(parser.parse_args().project))
