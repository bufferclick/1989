"""Retain the two original book-room rigs and the timed SpiderKey detach event."""

import gzip
import json

import numpy as np
from UnityPy.helpers.MeshHelper import MeshHandler


def recover(sf, out):
    raw = {}
    for slot, sid in enumerate((24783, 24768)):
        sk = sf.objects[sid].read()
        mesh = sk.m_Mesh.read()
        h = MeshHandler(mesh)
        h.process()
        material = sk.m_Materials[0].read()
        envs = {
            str(k): v for k, v in material.m_SavedProperties.m_TexEnvs if v.m_Texture
        }
        img = (envs.get("_MainTex") or envs["_BaseMap"]).m_Texture.read().image
        img.convert("RGBA").resize((512, 512)).save(
            out / f"crawl{slot}.webp", quality=90
        )
        for key, v, dtype in [
            ("pos", h.m_Vertices, "<f4"),
            ("n", h.m_Normals, "<f4"),
            ("uv", h.m_UV0, "<f4"),
            ("skin", h.m_BoneIndices, "<u2"),
            ("wt", h.m_BoneWeights, "<f4"),
            ("bone", [p.m_PathID for p in sk.m_Bones], "<i4"),
            (
                "bind",
                [
                    [[getattr(m, f"e{i}{j}") for j in range(4)] for i in range(4)]
                    for m in mesh.m_BindPose
                ],
                "<f4",
            ),
            (
                "ix",
                np.concatenate(
                    [
                        np.asarray(f).ravel() + (sub.baseVertex or 0)
                        for sub, f in zip(
                            mesh.m_SubMeshes, h.get_triangles(), strict=True
                        )
                    ]
                ),
                "<u4",
            ),
        ]:
            raw[f"{slot}_{key}"] = np.array(v, dtype)
        print(
            f"::notice title=Book room rig::{slot} {mesh.m_Name}: {len(h.m_Vertices)} vertices, {len(sk.m_Bones)} bones, {len(sk.m_Materials)} materials"
        )
    np.savez_compressed(out / "crawl-bodies.npz", **raw)
    anim = next(
        o.read()
        for o in sf.objects.values()
        if o.type.name == "Animation" and o.read().m_GameObject.m_PathID == 177
    )
    clips = {}
    for ptr in anim.m_Animations:
        clip = ptr.read()
        events = [[e.time, e.functionName] for e in clip.m_Events]
        curves = {}
        for k, axes, rows in [
            ("p", "xyz", clip.m_PositionCurves),
            ("q", "xyzw", clip.m_RotationCurves),
            ("s", "xyz", clip.m_ScaleCurves),
        ]:
            curves[k] = {
                r.path: [
                    [v.time, *[getattr(v.value, a) for a in axes]]
                    for v in r.curve.m_Curve
                ]
                for r in rows
                if r.curve.m_Curve
            }
        clips[str(ptr.m_PathID)] = dict(name=clip.m_Name, events=events, **curves)
        print(
            f"::notice title=PC crawl::{ptr.m_PathID} {clip.m_Name}, default {anim.m_Animation.m_PathID}, root {curves['p'].get('', [])[:1]}, events {events}"
        )
    (out / "crawl-clips.json.gz").write_bytes(
        gzip.compress(
            json.dumps(
                {"default": anim.m_Animation.m_PathID, "clips": clips},
                separators=(",", ":"),
            ).encode(),
            mtime=0,
        )
    )
