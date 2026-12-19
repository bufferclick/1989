"""Rebuild scene.json and UI assets from the repository's PC v1.0.3 release.

Usage: python tools/import_pc.py path/to/granny-legacy-rust-v1.0.3.zip OUTPUT_DIR
No PC player, scene binary or executable script is written to OUTPUT_DIR.
"""

import base64
import hashlib
from pathlib import Path
import struct
import sys
import tempfile
import zipfile

import UnityPy
from export_art import PREFIX, export
from export_layout import layout, write

DIGEST = "b1e05088f85beab1eb65afa9cef7d27172cc9860d17fbdf9de8f29d437088b99"
GRAPHICS = {"Button", "Image", "Slider", "TextMeshProUGUI", "Toggle"}


def title_scene(archive):
    def load(name):
        return next(iter(UnityPy.load(archive.read(PREFIX + name)).files.values()))

    resources = {}
    for bank in ["globalgamemanagers.assets", "sharedassets0.assets"]:
        resources[bank] = {
            str(o.path_id): [o.type.name, o.peek_name()]
            for o in load(bank).objects.values()
            if o.type.name in ("Sprite", "MonoScript", "Material", "MonoBehaviour")
        }
    scene = load("level0")
    ext = [""] + [e.path.split("/")[-1] for e in scene.externals]
    nodes = {}
    transforms = {}
    for obj in scene.objects.values():
        if obj.type.name == "GameObject":
            d = obj.read()
            nodes[obj.path_id] = {"n": d.m_Name, "on": bool(d.m_IsActive)}
        elif obj.type.name in ("Transform", "RectTransform"):
            transforms[obj.path_id] = obj.read()

    def xy(v):
        return [round(v.x, 5), round(v.y, 5)]

    for d in transforms.values():
        n = nodes[d.m_GameObject.m_PathID]
        n["p"] = (
            transforms[d.m_Father.m_PathID].m_GameObject.m_PathID
            if d.m_Father.m_PathID
            else 0
        )
        n["c"] = [transforms[c.m_PathID].m_GameObject.m_PathID for c in d.m_Children]
        n["s"] = xy(d.m_LocalScale)
        if hasattr(d, "m_AnchorMin"):
            n["r"] = [
                *xy(d.m_AnchorMin),
                *xy(d.m_AnchorMax),
                *xy(d.m_AnchoredPosition),
                *xy(d.m_SizeDelta),
                *xy(d.m_Pivot),
            ]
            n["z"] = round(d.m_LocalRotation.z, 5)
    for obj in scene.objects.values():
        if obj.type.name != "MonoBehaviour":
            continue
        raw = obj.get_raw_data()
        go = struct.unpack_from("<q", raw, 4)[0]
        f, idx = struct.unpack_from("<iq", raw, 16)
        typ = resources.get(ext[f], {}).get(str(idx), [None, ""])[1]
        if go in nodes and typ in GRAPHICS:
            nodes[go].setdefault("m", []).append(
                (typ, base64.b64encode(raw[32:]).decode())
            )
    return layout({"nodes": nodes, "externals": ext}, resources)


if __name__ == "__main__":
    path, dest = map(Path, sys.argv[1:])
    dest.mkdir(parents=True, exist_ok=True)
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != DIGEST:
            raise SystemExit("This importer targets the unmodified v1.0.3 PC release.")
    with zipfile.ZipFile(path) as archive, tempfile.TemporaryDirectory() as temp:
        panels = title_scene(archive)
        write(panels, dest / "scene.json")
        export(
            archive,
            dest / "pc",
            Path(temp),
            {r["sprite"] for rows in panels.values() for r in rows if r.get("sprite")},
        )
