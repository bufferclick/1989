"""Portable reference for the PC patrol actor: mesh, bind pose, authored walk
and patrol surfaces. Do not redistribute Windows binaries or every scene clip.
"""

import gzip
import json
from io import BytesIO
from pathlib import Path

import numpy as np
from UnityPy.helpers.MeshHelper import MeshHandler


def vector(v, axes):
    return [getattr(v, k) for k in axes]


def recover(sf, out, env, root):
    from crawl import recover as recover_crawl

    recover_crawl(sf, out)
    # Object IDs from AI_Granny fields and SkinnedMeshRenderer in pinned level1.
    sk = sf.objects[24762].read()
    mesh = sk.m_Mesh.read()
    h = MeshHandler(mesh)
    h.process()
    anim = sf.objects[24268].read()
    assert sk.m_GameObject.m_PathID == 173
    a = {
        "pos": np.asarray(h.m_Vertices, "<f4"),
        "normal": np.asarray(h.m_Normals, "<f4"),
        "uv": np.asarray(h.m_UV0, "<f4"),
        "skin": np.asarray(h.m_BoneIndices, "<u2"),
        "weights": np.asarray(h.m_BoneWeights, "<f4"),
        "bind": np.asarray(
            [
                [[getattr(m, f"e{i}{j}") for j in range(4)] for i in range(4)]
                for m in mesh.m_BindPose
            ],
            "<f4",
        ),
        "bone_ids": np.array([p.m_PathID for p in sk.m_Bones], "<i4"),
        "indices": np.concatenate(
            [
                np.asarray(f, np.uint32).reshape(-1, 3) + (sub.baseVertex or 0)
                for sub, f in zip(mesh.m_SubMeshes, h.get_triangles(), strict=True)
            ]
        ),
    }
    np.savez_compressed(out / "actor.npz", **a)
    # Preserve actual key times and values for the walk/idle rather than animate a still manually.
    clips = {}
    allclips = []
    for p in anim.m_Animations:
        if not p:
            continue
        clip = p.read()
        allclips.append([p.m_PathID, clip.m_Name])
        if p.m_PathID not in (1529, 1525) and "walk" not in clip.m_Name.lower():
            continue
        row = {}
        for key, arr, axes in [
            ("p", clip.m_PositionCurves, "xyz"),
            ("q", clip.m_RotationCurves, "xyzw"),
            ("s", clip.m_ScaleCurves, "xyz"),
            ("euler", clip.m_EulerCurves or [], "xyz"),
        ]:
            row[key] = {
                c.path: [[v.time, *vector(v.value, axes)] for v in c.curve.m_Curve]
                for c in arr
            }
        row["packed"] = [
            {
                "path": r.m_Path,
                "times": r.m_Times.m_NumItems,
                "quats": r.m_Values.m_NumItems,
            }
            for r in clip.m_CompressedRotationCurves
        ]
        row["name"] = clip.m_Name
        clips[str(p.m_PathID)] = row
    mat = sk.m_Materials[0].read()
    envs = {str(k): e for k, e in mat.m_SavedProperties.m_TexEnvs if e.m_Texture}
    e = envs.get("_MainTex") or envs.get("_BaseMap")
    assert e is not None, envs.keys()
    e.m_Texture.read().image.convert("RGBA").resize((512, 512)).save(
        out / "actor.webp", quality=91
    )
    stats = {
        "mesh": mesh.m_Name,
        "verts": len(a["pos"]),
        "tris": len(a["indices"]),
        "bones": len(a["bone_ids"]),
        "actor": 1076,
        "anim_go": anim.m_GameObject.m_PathID,
        "clips": allclips,
        "clip_curves": {
            k: [len(v[x]) for x in ("p", "q", "s", "euler", "packed")]
            for k, v in clips.items()
        },
    }
    (out / "walk.json.gz").write_bytes(
        gzip.compress(
            json.dumps(
                {"actor": stats, "curves": clips}, separators=(",", ":")
            ).encode(),
            mtime=0,
        )
    )
    # A level may load a NavMeshSurface component at runtime, not just NavMeshSettings.
    meshes = {}
    settings = []
    for o in sf.objects.values():
        if o.type.name == "NavMeshSettings":
            p = o.read().m_NavMeshData
            if p:
                settings.append([p.m_FileID, p.m_PathID])
                meshes[(p.deref().assets_file.name, p.m_PathID)] = p.read()
    for name in ["level1", "sharedassets1.assets", "resources.assets"]:
        other = (
            sf
            if name == "level1"
            else env.load_file(str(root / "Granny Legacy_Data" / name))
        )
        for o in other.objects.values():
            if o.type.name == "NavMeshData":
                meshes[(name, o.path_id)] = o.read()
    nav = []
    raw = BytesIO()
    for (name, i), obj in meshes.items():
        tiles = []
        for tile in obj.m_NavMeshTiles:
            b = bytes(tile.m_MeshData)
            tiles.append([raw.tell(), len(b)])
            raw.write(b)
        nav.append(
            {
                "asset": Path(name).name,
                "id": i,
                "name": obj.m_Name,
                "origin": vector(obj.m_Position, "xyz"),
                "rotation": vector(obj.m_Rotation, "xyzw"),
                "agent": obj.m_AgentTypeID,
                "tiles": tiles,
            }
        )
    data = raw.getvalue()
    (out / "navtiles.bin.gz").write_bytes(gzip.compress(data, mtime=0))
    (out / "navtiles.json").write_text(
        json.dumps({"settings": settings, "surfaces": nav}, indent=1)
    )
    print(
        "::notice title=Patrol actor and navmeshes::"
        + json.dumps(
            {
                **{k: v for k, v in stats.items() if k != "clips"},
                "nav": [[r["id"], r["name"], len(r["tiles"])] for r in nav],
                "tile_bytes": len(data),
                "header": data[:88].hex(),
            }
        )[:2800]
    )
