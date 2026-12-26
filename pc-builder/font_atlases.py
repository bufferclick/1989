"""Restore four missing dynamic TMP textures in the prepared project, not in Library.

These fonts shipped with source TTFs and empty glyph tables. Their atlas and
material PPtrs survived the export but the texture assets did not. A PNG can't
represent TMP's initial writable 0×0 Alpha8 texture. Give each native Texture2D
the missing GUID and fileID, and update only the PPtr's importer type (3 → 2).
"""

import re
import tempfile
from pathlib import Path

from editor_lock import marker_present
from startup_repair import PAYLOAD, Plan

RES = "Assets/Resources/fonts & materials/"
DEST = "Assets/BuffersAndroid/FontAtlases/"
# Exact consumer inventory: .asset plus these .mat variants in the same folder.
FONTS = {
    "Anton SDF": (
        "125d3d20958063e4293def4f616d46ac",
        (" Material", " - Drop Shadow", " - Outline", " - Sunny Days"),
    ),
    "Bangers SDF": (
        "00927b3a13b129843af4edd78b2880c1",
        (" Material", " - Drop Shadow", " - Outline", " Glow", " Logo"),
    ),
    "Electronic Highway Sign SDF": ("6db5332a863fabb43ab2e18095d6f2cb", (" Material",)),
    "Roboto-Bold SDF": (
        "b3afb2f4d9492cf4dbf6ffd7e7c713b2",
        (" Material", " - Drop Shadow", " - Surface"),
    ),
}


def native_reference(data, guid, rel):
    g = guid.encode()
    m = re.search(
        rb"\{fileID:\s*2800000,\s*guid:\s*" + g + rb",\s*type:\s*([23])\s*\}",
        data or b"",
    )
    if not m or data.count(g) != 1:
        raise ValueError("Unexpected TMP atlas reference; local file kept: " + rel)
    return data[: m.start(1)] + b"2" + data[m.end(1) :]


def prepare(plan, check, template):
    """Stage all texture, metadata and consumer writes before modifying the project."""
    owners = {
        guid.encode(): DEST + name + " Atlas.asset.meta"
        for name, (guid, _) in FONTS.items()
    }
    if owners:
        # Never introduce a duplicate GUID (e.g. an atlas the user restored elsewhere).
        for path in (plan.project / "Assets").rglob("*.meta"):
            check()
            if path.is_symlink():
                raise ValueError(
                    "Linked asset metadata while checking TMP atlas ownership"
                )
            with path.open("rb") as f:
                m = re.search(rb"(?m)^guid: ([a-f0-9]{32})\r?$", f.read(4096))
            if m and m[1] in owners and path != plan.project / owners[m[1]]:
                raise ValueError(
                    "TMP atlas GUID already belongs to another asset; local files kept: "
                    + path.relative_to(plan.project).as_posix()
                )

    added = 0
    references = 0
    for name, (guid, variants) in FONTS.items():
        check()
        font = RES + name + ".asset"
        data = plan.read(font)
        if not data or b"guid: 71c1514a6bd24e1e882cebbe1904ce04," not in data:
            raise ValueError(
                "Expected the original font upgraded to TMP 3.0.9: " + font
            )
        plan.change(font, data, native_reference(data, guid, font))
        references += 1
        rel = DEST + name + " Atlas.asset"
        texture = template.replace(b"__ATLAS_NAME__", (name + " Atlas").encode())
        meta = (
            "fileFormatVersion: 2\nguid: "
            + guid
            + "\nNativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 2800000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        ).encode()
        prior = plan.read(rel)
        existing_meta = plan.read(rel + ".meta")
        if existing_meta is None:
            if prior is not None and prior.replace(b"\r\n", b"\n") != texture.replace(
                b"\r\n", b"\n"
            ):
                raise ValueError("Unowned TMP texture; local file kept: " + rel)
            plan.install(rel + ".meta", meta)
        elif not all(
            existing_meta.splitlines().count(line) == 1
            for line in (
                b"guid: " + guid.encode(),
                b"NativeFormatImporter:",
                b"  mainObjectFileID: 2800000",
            )
        ):
            raise ValueError("Conflicting TMP atlas metadata; local file kept: " + rel)
        if prior is None:
            # A blank atlas is correct only for these original, empty *dynamic* fonts.
            if not data or not all(
                line in data.splitlines()
                for line in (
                    b"  m_AtlasPopulationMode: 1",
                    b"  m_ClearDynamicDataOnBuild: 1",
                    b"  m_GlyphTable: []",
                    b"  m_CharacterTable: []",
                )
            ):
                raise ValueError(
                    "Cannot reconstruct a populated or custom TMP atlas: " + font
                )
            plan.install(rel, texture)
            added += 1
        elif (
            b"--- !u!28 &2800000" not in prior.splitlines()
            or b"Texture2D:" not in prior.splitlines()
        ):
            raise ValueError("Conflicting TMP atlas asset; local file kept: " + rel)
        # An existing texture can have newly rasterized glyphs or Unity's updated
        # serialization. Never regenerate or reset it just because its bytes differ.
        for suffix in variants:
            mat = RES + name + suffix + ".mat"
            old = plan.read(mat)
            plan.change(mat, old, native_reference(old, guid, mat))
            references += 1
    return {
        "installed": added,
        "referencesChecked": references,
        "changedFiles": len(plan.changes),
    }


def repair(project, check=lambda: None):
    project = project.resolve()
    if marker_present(project) or not (project / "PortPreparation.json").is_file():
        raise ValueError("Close Unity and use the prepared project; keep Library/Bee.")
    with tempfile.TemporaryDirectory(dir=project, prefix="buffers-atlas-") as td:
        plan = Plan(project, Path(td))
        if (
            b"m_EditorVersion: 2022.3.62f2"
            not in (plan.read("ProjectSettings/ProjectVersion.txt") or b"")
            .removeprefix(b"\xef\xbb\xbf")
            .splitlines()
        ):
            raise ValueError("Unexpected Unity version for TMP atlas repair")
        result = prepare(plan, check, (PAYLOAD / "empty-tmp-atlas.yml").read_bytes())
        plan.apply(check)
        return result
