"""Bake original level1 geometry, placement, diffuse materials and collider mesh refs.

Coordinates stay in Unity's left-handed world (metres, +Y up, +Z forward).
Local mesh vertices are stored once, including when many instances share them.
Does not silently replace unsupported geometry with boxes or a guessed floor plan.
Usage: python bake.py EXTRACTED_PC_ROOT OUTPUT
"""

import gzip
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import UnityPy
from PIL import Image
from UnityPy.helpers.MeshHelper import MeshHandler

SIDE = 256
CELLS = 8


def v3(v):
    return np.array([v.x, v.y, v.z], dtype=np.float64)


def matrix(t):
    x, y, z, w = (getattr(t.m_LocalRotation, k) for k in "xyzw")
    m = np.eye(4)
    m[:3, :3] = np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    ) * v3(t.m_LocalScale)
    m[:3, 3] = v3(t.m_LocalPosition)
    return m


def vals(a):
    return np.asarray(a, dtype=np.float64).round(7).flatten().tolist()


def key(p):
    obj = p.deref()
    return (Path(obj.assets_file.name).name, obj.path_id)


def prop(n):
    return n if isinstance(n, str) else n.name


def packed(path, data):
    path.write_bytes(gzip.compress(data, compresslevel=6, mtime=0))


def bake(root, out):
    out.mkdir(parents=True, exist_ok=True)
    env = UnityPy.load(str(root / "Granny Legacy_Data" / "level1"))
    sf = env.file
    go = {}
    tr = {}
    tid = {}
    filters = {}
    world = {}
    paths = {}
    active = {}
    renderers = []
    colliders = []
    for o in sf.objects.values():
        t = o.type.name
        if t == "GameObject":
            d = o.read()
            go[o.path_id] = (d.m_Name, bool(d.m_IsActive))
        elif t in ("RectTransform", "Transform"):
            d = o.read()
            tr[d.m_GameObject.m_PathID] = d
            tid[o.path_id] = d.m_GameObject.m_PathID
        elif t == "MeshFilter":
            d = o.read()
            filters[d.m_GameObject.m_PathID] = d.m_Mesh
        elif t == "MeshRenderer":
            renderers.append(o)
        elif t == "MeshCollider":
            colliders.append(o)

    def resolve(g):
        if g not in world:
            d = tr[g]
            p = tid.get(d.m_Father.m_PathID)
            n, on = go[g]
            local = matrix(d)
            if p is None:
                world[g], paths[g], active[g] = local, n, on
            else:
                resolve(p)
                world[g] = world[p] @ local
                paths[g] = paths[p] + "/" + n
                active[g] = on and active[p]
        return world[g]

    for g in tr:
        resolve(g)
    bank = {}
    partcache = {}
    parts = []
    buf = bytearray()
    instances = []
    solid = {}
    errors = Counter()
    texcache = {}
    textures = []
    matcache = {}
    materials = []

    def geometry(p):
        k = key(p)
        if k not in bank:
            m = p.read()
            h = MeshHandler(m)
            h.process()
            pos = np.array(h.m_Vertices if h.m_Vertices else [], dtype="<f4").reshape(
                -1, 3
            )
            normal = (
                np.array(h.m_Normals, dtype="<f4")[:, :3]
                if h.m_Normals
                else np.zeros_like(pos)
            )
            uv = (
                np.array(h.m_UV0, dtype="<f2")[:, :2]
                if h.m_UV0
                else np.zeros((len(pos), 2), dtype="<f2")
            )
            groups = [
                np.asarray(f, dtype=np.uint32).reshape(-1, 3) + (sub.baseVertex or 0)
                for sub, f in zip(m.m_SubMeshes, h.get_triangles(), strict=True)
            ]
            bank[k] = (m.m_Name, pos, normal, uv, groups)
        return k, bank[k]

    def part_ids(p, si):
        k, (name, pos, norm, uv, groups) = geometry(p)
        ident = (k, si)
        if ident in partcache:
            return partcache[ident]
        res = []
        # Each block uses local u16 indices even on ES2. No mesh is duplicated per instance.
        for at in range(0, len(groups[si]), 21000):
            ix, idx = np.unique(
                groups[si][at : at + 21000].ravel(), return_inverse=True
            )
            pp = pos[ix, :3]
            assert np.isfinite(pp).all(), name
            vertex = np.zeros(
                len(ix), dtype=[("p", "<3f4"), ("uv", "<2f2"), ("n", "i1", (4,))]
            )
            vertex["p"] = pp
            vertex["uv"] = uv[ix]
            vertex["n"][:, :3] = (np.clip(norm[ix], -1, 1) * 127).round().astype("i1")
            assert vertex.dtype.itemsize == 20
            buf.extend(b"\0" * ((-len(buf)) % 4))
            off = len(buf)
            buf.extend(vertex.tobytes())
            buf.extend(idx.astype("<u2").tobytes())
            res.append(len(parts))
            parts.append(
                [off, len(ix), len(idx), vals(pp.min(axis=0)), vals(pp.max(axis=0))]
            )
        partcache[ident] = res
        return res

    textures.append(Image.new("RGBA", (SIDE, SIDE), "white"))

    def texid(p):
        if not p:
            return 0
        k = key(p)
        if k not in texcache:
            img = (
                p.read()
                .image.convert("RGBA")
                .resize((SIDE - 4, SIDE - 4), Image.Resampling.LANCZOS)
            )
            # Two wrapped gutters, for bilinear filtering across a repeating surface.
            pixels = np.pad(np.asarray(img), ((2, 2), (2, 2), (0, 0)), mode="wrap")
            tile = Image.fromarray(pixels)
            texcache[k] = len(textures)
            textures.append(tile)
        return texcache[k]

    def material(p):
        if not p:
            return 0
        k = key(p)
        if k not in matcache:
            m = p.read()
            props = m.m_SavedProperties
            envs = {prop(n): e for n, e in props.m_TexEnvs if e.m_Texture}
            e = envs.get("_BaseMap") or envs.get("_MainTex")
            color = {prop(n): c for n, c in props.m_Colors}
            c = color.get("_BaseColor") or color.get("_Color")
            tint = (
                [float(getattr(c, k)) for k in "rgba"]
                if c and hasattr(c, "r")
                else (
                    [float(getattr(c, k)) for k in "RGBA"]
                    if c
                    else [1.0, 1.0, 1.0, 1.0]
                )
            )
            matcache[k] = len(materials)
            materials.append(
                [
                    texid(e.m_Texture) if e else 0,
                    [e.m_Scale.x, e.m_Scale.y, e.m_Offset.x, e.m_Offset.y]
                    if e
                    else [1, 1, 0, 0],
                    tint,
                    m.m_Name,
                ]
            )
        return matcache[k]

    materials.append([0, [1, 1, 0, 0], [1, 1, 1, 1], "Default"])
    skipped = 0
    for o in renderers:
        d = o.read()
        g = d.m_GameObject.m_PathID
        p = filters.get(g)
        if not p or paths[g].split("/")[0] in ("UI_Elements", "Cutscenes"):
            skipped += 1
            continue
        try:
            _, (_, _, _, _, groups) = geometry(p)
            batch = d.m_StaticBatchInfo
            first = batch.firstSubMesh if batch and batch.subMeshCount else 0
            end = (
                min(first + batch.subMeshCount, len(groups))
                if batch and batch.subMeshCount
                else len(groups)
            )
            model = (
                world[g]
                if not batch or not batch.subMeshCount
                else world.get(tid.get(d.m_StaticBatchRoot.m_PathID), np.eye(4))
            )
            draws = []
            for si in range(first, end):
                mats = d.m_Materials
                m = material(mats[min(si - first, len(mats) - 1)]) if mats else 0
                draws.extend([[i, m] for i in part_ids(p, si)])
            if draws:
                instances.append(
                    [g, active[g] and bool(d.m_Enabled), vals(model[:3]), draws]
                )
        except (
            KeyError,
            IndexError,
            ValueError,
            AttributeError,
            FileNotFoundError,
            NotImplementedError,
            AssertionError,
            RuntimeError,
        ) as exc:
            errors["renderer " + type(exc).__name__ + ": " + str(exc)[:120]] += 1
    for o in colliders:
        d = o.read()
        p = d.m_Mesh
        if p:
            try:
                _, (_, _, _, _, groups) = geometry(p)
                solid[o.path_id] = [
                    v for i in range(len(groups)) for v in part_ids(p, i)
                ]
            except (
                KeyError,
                IndexError,
                ValueError,
                AttributeError,
                FileNotFoundError,
                NotImplementedError,
                AssertionError,
                RuntimeError,
            ) as exc:
                errors["collider " + type(exc).__name__ + ": " + str(exc)[:120]] += 1
    if not instances or not solid or len(textures) < 2:
        raise ValueError(
            "No usable original geometry/materials: " + str(errors.most_common(8))
        )
    from actors import recover

    recover(sf, out, env, root)
    from interior import collect

    collect(env, root, out)
    pages = []
    for first in range(0, len(textures), CELLS**2):
        page = Image.new("RGBA", (SIDE * CELLS, SIDE * CELLS))
        for i, t in enumerate(textures[first : first + CELLS**2]):
            page.paste(t, (i % CELLS * SIDE, i // CELLS * SIDE))
        name = f"level1-{len(pages)}.webp"
        page.save(out / name, quality=87, method=4)
        pages.append(name)
    packed(out / "geometry.bin.gz", buf)
    packed(
        out / "draws.json.gz",
        json.dumps(
            {
                "format": 1,
                "vertex_stride": 20,
                "cells": CELLS,
                "side": SIDE,
                "pages": pages,
                "parts": parts,
                "instances": instances,
                "materials": materials,
                "mesh_colliders": solid,
            },
            separators=(",", ":"),
            allow_nan=False,
        ).encode(),
    )
    report = {
        "unity": sf.unity_version,
        "level1_meshrenderers": len(renderers),
        "not_applicable": skipped,
        "rendered_instances": len(instances),
        "active_instances": sum(1 for _, on, *_ in instances if on),
        "unique_meshes": len(bank),
        "submesh_blocks": len(parts),
        "triangles_instanced": sum(
            parts[i][2] // 3 for _, _, _, draws in instances for i, m in draws
        ),
        "mesh_colliders": len(solid),
        "diffuse_textures": len(textures) - 1,
        "bytes": len(buf),
        "errors": dict(errors),
    }
    (out / "bake.json").write_text(json.dumps(report, indent=2) + "\n")
    print("::notice title=Original level meshes::" + json.dumps(report)[:3000])
    if len(instances) < 500:
        raise ValueError(
            "Too few of the authored renderers resolved; inspect the report"
        )


if __name__ == "__main__":
    bake(Path(sys.argv[1]), Path(sys.argv[2]))
