"""Compile the recovered house and the two authored starting vases for Android.
Input is the compact, verified PC bake, not a hand-designed map. Emit only used
texture tiles, world-space indexed chunks, collision triangles and player data.
Usage: python tools/stage_level.py output-assets-directory
"""

import gzip
import json
import math
import sys
from collections import defaultdict
from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parents[1]
PC = BASE / "art/pc/level1"
REF = BASE / "docs/pc-reference/gameplay"
IN = np.dtype([("p", "<3f4"), ("uv", "<2f2"), ("n", "i1", (4,))])
OUT = np.dtype(
    [("p", "<3f4"), ("uv", "<2f4"), ("tile", "u1", (4,)), ("tint", "u1", (4,))]
)
assert IN.itemsize == 20 and OUT.itemsize == 28


def read(p):
    with gzip.open(p, "rt") as f:
        return json.load(f)


def stage(dest):
    root = dest / "native/house"
    pages = dest / "native/pages"
    root.mkdir(exist_ok=True, parents=True)
    pages.mkdir(exist_ok=True, parents=True)
    d = read(PC / "draws.json.gz")
    geo = gzip.decompress((PC / "geometry.bin.gz").read_bytes())
    s = read(REF / "level1.json.gz")
    nodes = {int(k): v for k, v in s["nodes"].items()}
    comps = s["components"]
    fields = s["fields"]
    mats = d["materials"]

    @cache
    def model(g):
        n = nodes[g]
        x, y, z, w = n["q"]
        m = np.eye(4)
        m[:3, :3] = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ]
        ) * np.asarray(n["s"])
        m[:3, 3] = n["p"]
        return model(n["parent"]) @ m if n["parent"] else m

    @cache
    def path(g):
        n = nodes[g]
        return (path(n["parent"]) + "/" if n["parent"] else "") + n["name"]

    @cache
    def enabled(g):
        n = nodes[g]
        return n["on"] and (not n["parent"] or enabled(n["parent"]))

    def in_stage(g):
        return path(g).startswith(
            ("Granny's House/", "Objects/GrannyVase", "Objects/RegularVase")
        )

    def component(name):
        return next(
            (int(k), v[1], fields.get(k, {}))
            for k, v in comps.items()
            if v[0] == "MonoBehaviour" and v[2] == name
        )

    _, player, pc = component("MobileFPS")
    _, _, pick = component("PickRay")
    _, _, inventory = component("Inventory")
    defs = {r["itemName"]: r for r in inventory["ItemDefs"]}
    _, _, ch = component("CrouchHolder")
    tid = {n["tid"]: g for g, n in nodes.items()}
    ctrl = comps[str(pc["characterController"]["m_PathID"])]
    scale = float(np.linalg.norm(model(player)[:3, 1]))
    cam_go = comps[str(pc["playerCamera2"]["m_PathID"])][1]
    foot = model(player)[:3, 3].copy()
    foot[1] += (ctrl[4][1] - ctrl[6] / 2) * scale
    props = [{"name": "Static", "kind": "static", "pivot": [0, 0, 0], "go": 0}]
    owner = {}
    for g in sorted(nodes):
        k = path(g)
        name = nodes[g]["name"]
        item = {"Objects/GrannyVase": "Vase", "Objects/RegularVase": "Vase2"}.get(k)
        if enabled(g) and (
            item or k.endswith("DoorsAndClosets/House_Innedoor/Innerdoor")
        ):
            owner[g] = len(props)
            props.append(
                {
                    "name": defs[item]["textHighlighted"] if item else "Door",
                    "go": g,
                    "kind": "item" if item else "door",
                    "pivot": model(g)[:3, 3].tolist(),
                    "item_id": defs[item]["itemInt"] if item else 0,
                }
            )
    assert len(props) < 32

    @cache
    def parent_owner(g):
        return owner.get(g) or (
            parent_owner(nodes[g]["parent"]) if nodes[g]["parent"] else 0
        )

    def mesh(block):
        off, n, c, *_ = d["parts"][block]
        return np.frombuffer(geo, IN, n, off), np.frombuffer(
            geo, "<u2", c, off + 20 * n
        )

    tiles = {}
    old_pages = {}
    images = []
    size = 192
    pad = 2

    def tile(i):
        if i not in tiles:
            p, cell = divmod(i, d["cells"] ** 2)
            if p not in old_pages:
                old_pages[p] = Image.open(PC / d["pages"][p]).convert("RGBA")
            x, y = cell % d["cells"] * d["side"], cell // d["cells"] * d["side"]
            im = (
                old_pages[p]
                .crop((x + 2, y + 2, x + d["side"] - 2, y + d["side"] - 2))
                .resize((size - 2 * pad, size - 2 * pad), Image.Resampling.LANCZOS)
            )
            t = len(tiles)
            tiles[i] = t
            if t % 64 == 0:
                images.append(Image.new("RGBA", (8 * size, 8 * size)))
            a = np.pad(np.asarray(im), ((pad, pad), (pad, pad), (0, 0)), mode="wrap")
            images[-1].paste(Image.fromarray(a), (t % 8 * size, t % 64 // 8 * size))
        return tiles[i]

    chunks = defaultdict(list)
    light = np.array([-0.27, 0.84, -0.47])
    instance_count = 0
    for g, on, rows, draws in d["instances"]:
        if not on or not in_stage(g):
            continue
        instance_count += 1
        m = np.asarray(rows).reshape(3, 4)
        s3 = m[:, :3]
        normal = np.linalg.pinv(s3).T
        prop = parent_owner(g)
        for block, material in draws:
            vv, ii = mesh(block)
            pos = vv["p"] @ s3.T + m[:, 3]
            norm = vv["n"][:, :3] @ normal.T
            norm /= np.maximum(1e-5, np.linalg.norm(norm, axis=1, keepdims=True))
            lit = 0.59 + 0.35 * np.clip(norm @ light, -0.35, 1)
            tx, st, tint, _ = mats[material]
            t = tile(tx)
            v = np.zeros(len(vv), OUT)
            v["p"] = pos
            v["uv"] = vv["uv"] * np.asarray(st[:2]) + st[2:]
            v["tile"][:, :3] = [t % 8, t % 64 // 8, prop]
            v["tint"][:, :3] = (
                (255 * np.clip(np.array(tint[:3])[None, :] * lit[:, None], 0, 1))
                .round()
                .astype("u1")
            )
            v["tint"][:, 3] = round(255 * np.clip(tint[3], 0, 1))
            center = (pos.min(axis=0) + pos.max(axis=0)) * 0.5
            chunks[t // 64, prop, *np.floor(center / 18).astype(int)].append((v, ii))
    vbuf = bytearray()
    ibuf = bytearray()
    batches = []

    def emit(verts, idx, key):
        if not verts:
            return
        v = np.concatenate(verts)
        ii = np.concatenate(idx)
        p = v["p"]
        lo = p.min(axis=0)
        hi = p.max(axis=0)
        cen = (lo + hi) * 0.5
        r = float(np.linalg.norm(hi - lo) * 0.5)
        batches.append(
            [len(vbuf) // 28, len(ibuf) // 2, len(ii), key[0], key[1], *cen.tolist(), r]
        )
        vbuf.extend(v.tobytes())
        ibuf.extend(ii.astype("<u2").tobytes())

    for key in sorted(chunks):
        verts = []
        indices = []
        n = 0
        for v, ii in chunks[key]:
            if len(v) + n > 65535:
                emit(verts, indices, key)
                verts = []
                indices = []
                n = 0
            verts.append(v)
            indices.append(ii.astype(np.uint32) + n)
            n += len(v)
        emit(verts, indices, key)
    for i, img in enumerate(images):
        img.save(pages / f"house-{i}.webp", quality=89, method=4)
    (root / "vertices.bin").write_bytes(vbuf)
    (root / "indices.bin").write_bytes(ibuf)
    triangles = []
    box = np.array(
        [
            [-1, -1, -1],
            [1, -1, -1],
            [1, -1, 1],
            [-1, -1, 1],
            [-1, 1, -1],
            [1, 1, -1],
            [1, 1, 1],
            [-1, 1, 1],
        ],
        dtype=float,
    )
    faces = np.array(
        [
            (0, 1, 2),
            (0, 2, 3),
            (7, 6, 5),
            (7, 5, 4),
            (0, 4, 5),
            (0, 5, 1),
            (1, 5, 6),
            (1, 6, 2),
            (2, 6, 7),
            (2, 7, 3),
            (3, 7, 4),
            (3, 4, 0),
        ]
    )
    for id, c in comps.items():
        ty, g = c[:2]
        if (
            ty
            not in ("BoxCollider", "MeshCollider", "SphereCollider", "CapsuleCollider")
            or not c[2]
            or c[3]
            or not in_stage(g)
            or not enabled(g)
        ):
            continue
        m = model(g)
        owner_id = parent_owner(g)
        shapes = []
        if ty == "MeshCollider":
            for block in d["mesh_colliders"].get(id, []):
                v, ii = mesh(block)
                shapes.append((v["p"], ii.reshape(-1, 3)))
        elif ty == "BoxCollider":
            shapes.append((box * np.asarray(c[5:8]) * 0.5 + c[4], faces))
        else:
            # Authored sphere/capsule hull, used only for environment/static props.
            rad = c[5]
            half = max(0, c[6] / 2 - rad) if ty == "CapsuleCollider" else 0
            axis = c[7] if ty == "CapsuleCollider" else 1
            v = []
            ix = []
            for sgn in (-1, 1):
                for j in range(5):
                    lat = sgn * (math.pi / 2) * (1 - j / 4 if sgn < 0 else j / 4)
                    for k in range(12):
                        theta = k * math.tau / 12
                        r = math.cos(lat) * rad
                        q = [
                            r * math.cos(theta),
                            sgn * half + rad * math.sin(lat),
                            r * math.sin(theta),
                        ]
                        q[axis], q[1] = q[1], q[axis]
                        v.append(q)
            for rings in range(9):
                for k in range(12):
                    a = rings * 12 + k
                    b = rings * 12 + (k + 1) % 12
                    ix.extend([(a, b, a + 12), (b, b + 12, a + 12)])
            shapes.append((np.array(v) + c[4], np.array(ix)))
        for v, ix in shapes:
            pp = (v @ m[:3, :3].T + m[:3, 3])[ix].reshape(-1, 9)
            rec = np.empty(len(pp), dtype=[("p", "<9f4"), ("owner", "<u4")])
            rec["p"] = pp
            rec["owner"] = owner_id
            triangles.append(rec)
    collision = np.concatenate(triangles)
    (root / "collision.bin").write_bytes(collision.tobytes())
    forward = model(player)[:3, 2]
    source = {
        "go": player,
        "feet": foot.tolist(),
        "yaw": math.atan2(forward[0], forward[2]),
        "eye": float(model(cam_go)[1, 3] - foot[1]),
        "radius": ctrl[5] * scale,
        "height": ctrl[6] * scale,
        "step": ctrl[7] * scale,
        "slope_deg": ctrl[8],
        "speed": pc["moveSpeed"],
        "fall_speed": pc["FallSpeed"],
        "pitch_limits": [pc["minXRotation"], pc["maxXRotation"]],
        "reach": pick["RaycastDis"],
    }
    info = {
        "format": 1,
        "page_count": len(images),
        "tile_side": size,
        "batches": batches,
        "props": props,
        "player": source,
        "source": "level1",
        "renderers": instance_count,
        "collision_triangles": len(collision),
    }
    (root / "level.json").write_text(
        json.dumps(info, separators=(",", ":"), allow_nan=False)
    )
    print(
        f"PC level1: {instance_count} active renderers, {len(ibuf) // 6} triangles in {len(batches)} draws, {len(images)} pages ({len(tiles)} original tiles), {len(collision)} collision triangles, {len(props) - 1} interactive props."
    )


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
