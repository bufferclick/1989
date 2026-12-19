"""Compile the recovered house, interactive props, patrol surface and skinned actor for Android.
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
from level_motion import navigation, poses, trs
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
        m = trs(n["p"], n["q"], n["s"])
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
    _, _, puzzles = component("HandlePuzzles")
    _, granny, ai = component("AI_Granny")
    _, _, eyes = component("Eyes_Granny")
    _, _, controller = component("EnemyController")
    tid = {n["tid"]: g for g, n in nodes.items()}
    ctrl = comps[str(pc["characterController"]["m_PathID"])]
    scale = float(np.linalg.norm(model(player)[:3, 1]))
    cam_go = comps[str(pc["playerCamera2"]["m_PathID"])][1]
    foot = model(player)[:3, 3].copy()
    foot[1] += (ctrl[4][1] - ctrl[6] / 2) * scale
    props = [{"name": "Static", "kind": "static", "pivot": [0, 0, 0], "go": 0}]
    owner = {}

    def add(g, kind, name, **fields):
        assert g not in owner, (g, kind)
        owner[g] = len(props)
        props.append(
            dict(name=name, go=g, kind=kind, pivot=model(g)[:3, 3].tolist(), **fields)
        )

    def field_rows(name):
        return {
            v[1]: fields[k]
            for k, v in comps.items()
            if v[0] == "MonoBehaviour" and v[2] == name and k in fields
        }

    item_data = field_rows("ItemSeedData")
    item_slots = field_rows("ItemPresetSetup")
    anim = field_rows("AnimatedStuff")
    clips = json.loads((PC / "interior.json").read_text())
    forced = set()

    def ref(obj, k):
        return obj[k]["m_PathID"]

    def refpos(obj, k):
        return model(tid[ref(obj, k)])[:3, 3].round(6).tolist()

    for g in sorted(nodes):
        k = path(g)
        item = {"Objects/GrannyVase": "Vase", "Objects/RegularVase": "Vase2"}.get(k)
        if g == 1380:
            item = "Screwdriver"
        spawn = []
        if (
            g in item_slots
            and g in item_data
            and item_data[g]["itemName"]
            in (
                "Pliers",
                "Hammer",
                "PDKey",
                "MasterKey",
                "Battery",
                "Code",
                "SafeKey",
                "CarKey",
                "Remote",
                "Winch",
                "PlayKey",
            )
        ):
            item = item_data[g]["itemName"]
            spawn = [
                refpos(item_slots[g], f"Position{label}_P{i}")
                for i in range(1, 6)
                for label in ("Main", "Extra")
            ]
            forced.add(g)
        if item:
            definition = defs[item]
            add(
                g,
                "item",
                definition["textHighlighted"],
                item_id=definition["itemInt"],
                spawn=spawn,
            )
        elif (
            g in anim
            and in_stage(g)
            and enabled(g)
            and anim[g]["ClosedName"]
            in (
                "Drawer",
                "Innerdoor",
                "SmallDrawer",
                "KitchenDoor",
                "ClosetDoorR",
                "ClosetDoorL",
                "GarderobDoor",
                "MetalLockerDoor",
                "SmallDoor",
                "FridgeDoor",
                "OuthouseDoor",
                "MeatDoor",
                "OldHouseWoodenDoor",
                "Baklucka",
                "PlayHouseDoor",
            )
        ):
            a = anim[g]
            if a["OpenAnimation"]["m_FileID"]!=2:continue
            clip = clips[str(ref(a, "OpenAnimation"))]
            pm = model(nodes[g]["parent"])
            qp = clip.get("q", {}).get("")
            e = clip.get("e", {}).get("")
            pp = clip.get("p", {}).get("")
            dx = np.zeros(3)
            angle = 0.0
            if pp:
                dx = pm[:3, :3] @ (np.array(pp[-1][1:]) - np.array(pp[0][1:]))
            if qp:
                qr = lambda row: trs([0, 0, 0], row[1:], np.ones(3))[:3, :3]
                rot = pm[:3, :3] @ qr(qp[1]) @ qr(qp[0]).T @ np.linalg.inv(pm[:3, :3])
                angle = math.atan2(rot[0, 2], rot[2, 2])
            elif e:
                angle = math.radians(e[-1][2] - e[0][2])
            if np.linalg.norm(dx) < 0.001 and abs(angle) < 0.001:
                continue
            kind = "drawer" if "Drawer" in a["ClosedName"] else "door"
            needs = {"SmallDoorRemote": 24, "Baklucka": 9, "PlayHouseDoor": 23}.get(
                nodes[g]["name"], 0
            )
            add(
                g,
                kind,
                "Drawer" if kind == "drawer" else "Door",
                open_shift=dx.round(6).tolist(),
                open_yaw=angle,
                seconds=a["OpeningTimer"],
                needs=needs,
            )
    add(
        ref(puzzles, "SafeDoorAnim"),
        "safe",
        "Safe",
        needs=27,
        open_yaw=math.pi * 0.5,
        seconds=0.6,
    )
    add(4062, "exit", "Front door")
    for key, kind, label, tool, bit in [
        ("PlankDoor", "plank", "Door plank", 14, 0),
        ("HanglockDoor", "lock", "Padlock", 15, 1),
        ("Cable1", "lock", "Door wire", 2, 2),
        ("Cable2", "lock", "Basement wire", 2, 4),
        ("Cable1B", "unlocked", "Cut wire", 0, 2),
        ("Cable2B", "unlocked", "Cut wire", 0, 4),
    ]:
        g = ref(puzzles, key)
        add(g, kind, label, needs=tool, bit=bit)
        forced.add(g)
    for g, kind, label, tool, bit in [
        (1214, "lock", "Code lock", 11, 8),
        (796, "lock", "Battery lock", 3, 16),
        (118, "mechanism", "Switch lock", 0, 32),
        (317, "panel", "Switch panel", 28, 32),
        (316, "lever", "Switch", 0, 32),
    ] + [(g, "screw", "Panel screw", 28, 32) for g in (259, 576, 872, 1163)]:
        add(g, kind, label, needs=tool, bit=bit)
        forced.add(g)
    add(granny, "enemy", "Granny")
    assert len(props) <= 128

    @cache
    def parent_owner(g):
        return owner.get(g) or (
            parent_owner(nodes[g]["parent"]) if nodes[g]["parent"] else 0
        )

    @cache
    def include(g):
        if g in forced:
            return True
        # Keep disabled children disabled even when baking a selectable item root.
        if parent_owner(g) and props[parent_owner(g)]["go"] in forced:
            return nodes[g]["on"] and include(nodes[g]["parent"])
        return enabled(g) and (in_stage(g) or g in owner and g != granny)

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
            if i < 0:
                im = Image.open(PC / "actor.webp").convert("RGBA")
            else:
                p, cell = divmod(i, d["cells"] ** 2)
                if p not in old_pages:
                    old_pages[p] = Image.open(PC / d["pages"][p]).convert("RGBA")
                x, y = cell % d["cells"] * d["side"], cell // d["cells"] * d["side"]
                im = old_pages[p].crop(
                    (x + 2, y + 2, x + d["side"] - 2, y + d["side"] - 2)
                )
            im = im.resize((size - 2 * pad, size - 2 * pad), Image.Resampling.LANCZOS)
            t = len(tiles)
            tiles[i] = t
            if t % 64 == 0:
                images.append(Image.new("RGBA", (8 * size, 8 * size)))
            a = np.pad(np.asarray(im), ((pad, pad), (pad, pad), (0, 0)), mode="wrap")
            images[-1].paste(Image.fromarray(a), (t % 8 * size, t % 64 // 8 * size))
        return tiles[i]

    chunks = defaultdict(list)
    light = np.array([-0.27, 0.84, -0.47])
    render_state = defaultdict(list)
    for c in comps.values():
        if c[0] == "MeshRenderer":
            render_state[c[1]].append(c)
    instance_count = 0
    for g, on, rows, draws in d["instances"]:
        if not include(g) or not any(v[2] for v in render_state.get(g, [])):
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
            chunks[t // 64, prop, -1, *np.floor(center / 18).astype(int)].append(
                (v, ii)
            )
    frames, uv, indices, period = poses(PC, nodes, model, path, tid)
    t = tile(-1)
    gp = np.asarray(props[owner[granny]]["pivot"])
    for phase, (pos, norm) in enumerate(frames):
        v = np.zeros(len(pos), OUT)
        v["p"] = pos + gp
        v["uv"] = uv
        v["tile"][:, :3] = [t % 8, t % 64 // 8, owner[granny]]
        lightness = np.clip(0.72 + 0.2 * (norm @ light), 0, 1)
        v["tint"][:, :3] = np.round(255 * lightness[:, None]).astype("u1")
        v["tint"][:, 3] = 255
        chunks[t // 64, owner[granny], phase, 0, 0, 0].append((v, indices))
    npc = {
        "prop": owner[granny],
        "spawns": [refpos(controller, f"Pos{i}Granny") for i in range(1, 5)],
        "waypoints": [
            model(tid[w["m_PathID"]])[:3, 3].round(5).tolist() for w in ai["Waypoints"]
        ],
        "eye": float(model(comps[str(ref(eyes, "CameraView"))][1])[1, 3] - gp[1]),
        "range_sq": eyes["ViewRange"],
        "fov": comps[str(ref(eyes, "CameraView"))][3],
        "lost": eyes["MaxVisionConvinced"],
        "search": ai["MaxSearch"],
        "capture": ai["DistanceJumpscare"],
        "arrive": ai["DistanceFromNav"],
        "walk": ai["Walk_Speed"],
        "run": ai["Run_Speed"],
        "period": period,
        "frames": len(frames) - 1,
    }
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
            [
                len(vbuf) // 28,
                len(ibuf) // 2,
                len(ii),
                key[0],
                key[1],
                *cen.tolist(),
                r,
                key[2],
            ]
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
            or not include(g)
            or parent_owner(g) == owner[granny]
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
        "format": 2,
        "nav": navigation(PC),
        "granny": npc,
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
