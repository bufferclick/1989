"""Decode Unity 2022 DNAV convex polygons and skin the actual level1 walk clip.
Kept independent of Android APIs so the offline stage and tests use identical data.
"""

import gzip
import json
import struct
from bisect import bisect_right
from functools import cache

import numpy as np


def trs(p, q, s):
    x, y, z, w = q
    m = np.eye(4)
    m[:3, :3] = (
        np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ]
        )
        * s
    )
    m[:3, 3] = p
    return m


def navigation(pc):
    banks = json.loads((pc / "navtiles.json").read_text())
    b = gzip.decompress((pc / "navtiles.bin.gz").read_bytes())
    s = next(
        r for r in banks["surfaces"] if r["name"] == "NavMesh-NavMeshGrannyGrandpa"
    )
    polys = []
    links = []
    outside = []
    m = trs(s["origin"], s["rotation"], np.ones(3))
    for offset, size in s["tiles"]:
        h = struct.unpack_from("<11i7f", b, offset)
        assert h[:2] == (0x444E4156, 16) and h[4] == s["agent"]
        np_, nv = h[5:7]
        p = (
            np.frombuffer(b, "<f4", nv * 3, offset + 72).reshape(nv, 3) @ m[:3, :3].T
            + m[:3, 3]
        )
        start = len(polys)
        k = offset + 72 + nv * 12
        assert k + np_ * 32 <= offset + size
        for i in range(np_):
            row = struct.unpack_from("<12HIB3x", b, k + 32 * i)
            count = row[-1]
            assert 2 < count <= 6
            v = p[list(row[:count])]
            idx = len(polys)
            polys.append(v.round(5).tolist())
            links.append([])
            for j, nei in enumerate(row[6 : 6 + count]):
                if not nei:
                    continue
                a, bb = v[j], v[(j + 1) % count]
                mid = (a + bb) * 0.5
                if nei & 0x8000:
                    outside.append((idx, nei & 255, a, bb))
                else:
                    assert 1 <= nei <= np_
                    links[idx].append([start + nei - 1, *mid.round(5).tolist()])
    # Neighbouring tiles may tessellate a boundary differently. Link the
    # overlapping part of each portal only; never connect stacked storeys.
    for i, di, a, bb in outside:
        axis = 2 if di in (0, 4) else 0
        other = 2 - axis
        for j, dj, c, d in outside:
            if dj != (di + 4) % 8 or abs(a[other] - c[other]) > 0.025:
                continue
            lo = max(min(a[axis], bb[axis]), min(c[axis], d[axis]))
            hi = min(max(a[axis], bb[axis]), max(c[axis], d[axis]))
            if (
                hi - lo < 0.005
                or max(abs(bb[axis] - a[axis]), abs(d[axis] - c[axis])) < 0.001
            ):
                continue
            at = (lo + hi) * 0.5
            y1 = np.interp(at, *sorted_cols(a, bb, axis))
            y2 = np.interp(at, *sorted_cols(c, d, axis))
            if abs(y1 - y2) > 0.6:
                continue
            mid = (a + bb) * 0.5
            mid[1] = (y1 + y2) * 0.5
            mid[axis] = at
            links[i].append([j, *mid.round(5).tolist()])
    assert len(polys) > 300 and sum(map(len, links)) > len(polys)
    return {"polys": polys, "links": links}


def sorted_cols(a, b, axis):
    if a[axis] > b[axis]:
        a, b = b, a
    return [a[axis], b[axis]], [a[1], b[1]]


def poses(pc, nodes, model, path, tid, frames=12):
    with gzip.open(pc / "walk.json.gz") as f:
        j = json.load(f)
    with np.load(pc / "actor.npz", allow_pickle=False) as a:
        actor = j["actor"]["actor"]
        anim = j["actor"]["anim_go"]
        sk = a["skin"]
        wt = a["weights"]
        pos = a["pos"]
        norm = a["normal"]
        uv = a["uv"]
        ix = a["indices"].ravel()
        bones = [tid[i] for i in a["bone_ids"]]
        bind = a["bind"]
        xform = np.linalg.inv(model(actor))
        prefix = path(anim) + "/"
        assert sk.shape == wt.shape and np.allclose(wt.sum(axis=1), 1, atol=1e-3)
        posed = []
        duration = 0.0
        for f in range(frames + 1):
            clip = j["curves"]["1529" if f else "1525"]
            duration = max(v[-1][0] for v in clip["q"].values())
            t = max(0, f - 1) * duration / frames

            def sample(kind, n, default, clip=clip, t=t):
                vals = clip[kind].get(n)
                if not vals:
                    return default
                ii = max(0, bisect_right([v[0] for v in vals], t) - 1)
                a = np.asarray(vals[ii])
                b = np.asarray(vals[min(ii + 1, len(vals) - 1)])
                ratio = np.clip((t - a[0]) / max(b[0] - a[0], 1e-9), 0, 1)
                y = b[1:]
                x = a[1:]
                if kind == "q" and x @ y < 0:
                    y = -y
                z = x * (1 - ratio) + y * ratio
                return z / max(np.linalg.norm(z), 1e-8) if kind == "q" else z

            @cache
            def world(g):
                if g == anim:
                    return xform @ model(anim)
                row = nodes[g]
                n = path(g).removeprefix(prefix)
                return world(row["parent"]) @ trs(
                    *(sample(k, n, row[k]) for k in ("p", "q", "s"))
                )

            transforms = np.stack(
                [world(bone) @ b for bone, b in zip(bones, bind, strict=True)]
            )
            skin = (transforms[sk] * wt[:, :, None, None]).sum(axis=1)
            p = np.einsum("nij,nj->ni", skin[:, :3, :3], pos) + skin[:, :3, 3]
            n = np.einsum("nij,nj->ni", skin[:, :3, :3], norm)
            n /= np.maximum(1e-6, np.linalg.norm(n, axis=1, keepdims=True))
            assert np.isfinite(p).all() and 1.0 < np.ptp(p[:, 1]) < 8.0, (
                "bad skinned extents",
                p.min(axis=0),
                p.max(axis=0),
            )
            posed.append((p, n))
    return posed, uv, ix, duration
