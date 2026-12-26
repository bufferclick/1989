"""Resolve font, atlas and material PPtrs in the pinned project, without running Unity."""

import hashlib
import re
import struct
import sys
import zipfile
from pathlib import PurePosixPath

REF = re.compile(
    r"\{fileID:\s*(-?\d+)(?:,\s*guid:\s*([a-f0-9]{32}),\s*type:\s*(\d+))?\s*\}"
)


def value(text, key):
    m = re.search(r"(?m)^  " + re.escape(key) + r": *([^\n]*)", text)
    return m[1] if m else "absent"


def audit(path):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        guids = {}
        for p in names:
            if p.startswith("Assets/") and p.endswith(".meta"):
                guid = re.search(rb"(?m)^guid: ([a-f0-9]{32})", z.read(p))
                if guid:
                    guids[guid[1].decode()] = p[:-5]

        def target(raw):
            ref = REF.fullmatch(raw)
            return guids.get(ref[2]) if ref else None

        fonts = sorted(
            n
            for n in names
            if n.startswith("Assets/Resources/fonts & materials/")
            and n.endswith(".asset")
        )
        rows, missing = [], set()
        for p in fonts:
            text = z.read(p).decode("utf-8-sig").replace("\r", "")
            match = re.search(r"(?m)^  m_AtlasTextures:\n  - (\{[^}\n]+\})", text)
            atlas = match[1] if match else "absent"
            image = target(atlas)
            mat = target(value(text, "material"))
            mt = z.read(mat).decode("utf-8-sig").replace("\r", "") if mat else ""
            # The export does not require a particular YAML spelling for map entries.
            # Report the matching texture PPtr in the resolved material; a text scan
            # does not establish a live shader property or rendered appearance.
            pointer = REF.fullmatch(atlas)
            shared = (
                sum(ref.groups() == pointer.groups() for ref in REF.finditer(mt))
                if pointer
                else 0
            )
            wh = None
            if image and image.endswith(".png"):
                with z.open(image) as f:
                    wh = struct.unpack(">II", f.read(24)[16:])
            if not image and pointer and pointer[2]:
                missing.add(pointer[2].encode())
            rows.append(
                " ".join(
                    str(v)
                    for v in (
                        PurePosixPath(p).name,
                        "population/clear",
                        value(text, "m_AtlasPopulationMode"),
                        value(text, "m_ClearDynamicDataOnBuild"),
                        "glyphs/chars",
                        text.count("  - m_Index:"),
                        text.count("  - m_ElementType:"),
                        "atlas",
                        atlas,
                        image,
                        wh,
                        "material",
                        mat,
                        "matching atlas PPtrs in material",
                        shared,
                        "source",
                        target(value(text, "m_SourceFontFile")),
                    )
                )
            )
        for i in range(0, len(rows), 4):
            print(
                "::notice title=Original TMP font and atlas references::"
                + " | ".join(rows[i : i + 4])
            )
        sites = []
        for n in sorted(names):
            if n.endswith(("/", ".meta")) or not n.startswith(
                ("Assets/", "ProjectSettings/")
            ):
                continue
            with z.open(n) as f:
                head = f.read(10)
                if b"%YAML" not in head:
                    continue
                data = head + f.read()
            for g in missing:
                if g in data:
                    sites.append(
                        n
                        + " "
                        + g.decode()
                        + " x"
                        + str(data.count(g))
                        + " "
                        + hashlib.sha256(data).hexdigest()
                    )
        print("::notice title=Dangling atlas GUID use sites::" + " | ".join(sites))


if __name__ == "__main__":
    audit(sys.argv[1])
