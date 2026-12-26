"""Stage the two book-room actors and sample the actual crawl/DetachKey clip.

Keep root travel at display interpolation rate and use a bounded palette of
skinned poses (selected by bone-space error), rather than duplicating a mesh
for every frame of a 68-second animation. The key uses the transform on its
own event frame, independently of that visual pose budget.
"""

import gzip
import json
import math
from functools import cache

import numpy as np
from level_motion import trs


def prepare(pc, nodes, model, path, tid, spawn):
    data = json.loads(gzip.decompress((pc / "crawl-clips.json.gz").read_bytes()))
    clip = data["clips"][str(data["default"])]
    events = {name: t for t, name in clip["events"]}
    end = events["MomOFF"]
    release = events["DetachKey"]
    hz = 12
    times = np.append(np.minimum(np.arange(math.ceil(end * hz) + 1) / hz, end), release)
    curves = {
        k: {s: np.asarray(v) for s, v in clip[k].items()} for k in ("p", "q", "s")
    }
    root = 177
    prefix = path(root) + "/"

    def sample(g, k):
        name = "" if g == root else path(g).removeprefix(prefix)
        curve = curves[k].get(name)
        base = np.asarray(nodes[g][k])
        if curve is None:
            return np.broadcast_to(base, (len(times), len(base)))
        vals = curve[:, 1:].copy()
        if k == "q":
            # Unity sign-equivalent quaternions must interpolate on one hemisphere.
            signs = np.r_[
                1, np.cumprod(np.where((vals[:-1] * vals[1:]).sum(axis=1) < 0, -1, 1))
            ]
            vals *= signs[:, None]
        out = np.stack([np.interp(times, curve[:, 0], v) for v in vals.T], axis=1)
        return (
            out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
            if k == "q"
            else out
        )

    @cache
    def world(g):
        p, q, s = (sample(g, k) for k in ("p", "q", "s"))
        local = np.stack([trs(*v) for v in zip(p, q, s, strict=True)])
        parent = nodes[g]["parent"]
        return (model(parent) if g == root else world(parent)) @ local

    def quat(r):
        # Positive or negative scalar parts both describe valid unit rotations.
        i = np.argmax(
            [
                1 + np.trace(r),
                1 + 2 * r[0, 0] - np.trace(r),
                1 + 2 * r[1, 1] - np.trace(r),
                1 + 2 * r[2, 2] - np.trace(r),
            ]
        )
        a = (i - 1) % 4
        if i == 0:
            w = math.sqrt(1 + np.trace(r)) * 0.5
            v = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]) / (
                4 * w
            )
            return [*v, w]
        b = (a + 1) % 3
        c = (a + 2) % 3
        q = np.zeros(4)
        q[a] = math.sqrt(1 + 2 * r[a, a] - np.trace(r)) * 0.5
        q[b] = (r[b, a] + r[a, b]) / (4 * q[a])
        q[c] = (r[c, a] + r[a, c]) / (4 * q[a])
        q[3] = (r[c, b] - r[b, c]) / (4 * q[a])
        return q.tolist()

    rootworld = world(root)
    u, _, v = np.linalg.svd(rootworld[:, :3, :3])
    rot = u @ v
    origin = model(root)[:3, 3]
    key = world(516)[-1, :3, 3]
    info = {
        "hz": hz,
        "end": end,
        "detach": release,
        "key_at": key.round(6).tolist(),
        "motion": [
            [float(t), (p - origin).round(6).tolist(), np.round(quat(r), 7).tolist()]
            for t, p, r in zip(times[:-1], rootworld[:-1, :3, 3], rot[:-1], strict=True)
        ],
    }
    drawn = []
    with np.load(pc / "crawl-bodies.npz", allow_pickle=False) as a:
        for slot, go in enumerate((1636, root)):

            def arr(key, slot=slot):
                return a[f"{slot}_{key}"]

            bones = [tid[x] for x in arr("bone")]
            bind = arr("bind")
            sk = arr("skin")
            wt = arr("wt")
            pos = arr("pos")
            normal = arr("n")
            uv = arr("uv")
            ix = arr("ix")
            assert ix.max() < 65536
            if slot:
                b = np.stack([world(g) for g in bones], axis=1)[:-1].copy()
                b[:, :, :3, 3] -= rootworld[:-1, None, :3, 3]
                b[:, :, :3, :] = np.swapaxes(rot[:-1], 1, 2)[:, None] @ b[:, :, :3, :]
                b = b @ bind
                feats = b[:, :, :3, :].reshape((len(b), -1))
                near = np.full(len(b), np.inf)
                pick = [0]
                poses = np.zeros(len(b), int)
                for j in range(28):
                    dist = np.square(feats - feats[pick[-1]]).sum(axis=1)
                    poses[dist < near] = j
                    near = np.minimum(dist, near)
                    if j == 27 or near.max() < 0.0001:
                        break
                    pick.append(int(near.argmax()))
                info["poses"] = poses.tolist()
                frames = b[pick]
                offset = origin
            else:
                frames = np.stack([model(g) for g in bones])[None] @ bind
                offset = spawn - model(go)[:3, 3]
            for index, tf in enumerate(frames):
                p, n = skin_pose(tf, sk, wt, pos, normal, offset)
                drawn.append((go, index if slot else -1, slot, p, n, uv, ix))
    return info, drawn


def skin_pose(tf, sk, wt, pos, normal, offset):
    skin = (tf[sk] * wt[:, :, None, None]).sum(axis=1)
    p = np.einsum("nij,nj->ni", skin[:, :3, :3], pos) + skin[:, :3, 3] + offset
    n = np.einsum("nij,nj->ni", skin[:, :3, :3], normal)
    n /= np.maximum(1e-6, np.linalg.norm(n, axis=1, keepdims=True))
    if not np.isfinite(p).all():
        raise ValueError("Invalid skinned position")
    return p, n


def crow_rigs(pc, model, tid):
    result = []
    with np.load(pc / "crow-bodies.npz", allow_pickle=False) as a:
        for slot, go in enumerate((182, 756, 25, 393)):

            def take(k, slot=slot):
                return a[f"{slot}_{k}"]

            tf = np.stack([model(tid[t]) for t in take("bone")]) @ take("bind")
            p, n = skin_pose(tf, take("skin"), take("wt"), take("pos"), take("n"), 0)
            result.append((go, -1, 2, p, n, take("uv"), take("ix")))
    return result
