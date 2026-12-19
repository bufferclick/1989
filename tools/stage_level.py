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
from book_room import crow_rigs
from book_room import prepare as book_room
from cabinet import prepare as cabinet_puzzle
from level_motion import navigation, poses, trs
from PIL import Image
from prop_motion import track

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

    @cache
    def facing(g):
        q = trs([0, 0, 0], nodes[g]["q"], [1, 1, 1])[:3, :3]
        parent = nodes[g]["parent"]
        return facing(parent) @ q if parent else q

    def axis_angle(r):
        # Quaternion-free axis-angle, including the exactly-180-degree case.
        axis = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]])
        sn = float(np.linalg.norm(axis))
        theta = math.atan2(sn, float(np.trace(r) - 1))
        if sn > 1e-6:
            axis /= sn
        elif theta > 1.0:
            axis = np.linalg.eigh((r + r.T) * 0.5)[1][:, -1]
        else:
            axis = np.array([0.0, 1.0, 0.0])
        return [*axis.round(7).tolist(), theta]

    def hinge(g, clip):
        pm = model(nodes[g]["parent"])
        qp = clip.get("q", {}).get("")
        e = clip.get("e", {}).get("")
        pp = clip.get("p", {}).get("")
        dx = np.zeros(3)
        angle = 0.0
        axis = np.array([0.0, 1.0, 0.0])
        if pp:
            dx = pm[:3, :3] @ (np.array(pp[-1][1:]) - np.array(pp[0][1:]))
        if qp:

            def qr(row):
                return trs([0, 0, 0], row[1:], np.ones(3))[:3, :3]

            rot = pm[:3, :3] @ qr(qp[1]) @ qr(qp[0]).T @ np.linalg.inv(pm[:3, :3])
            # Project the conjugated parent-space rotation onto SO(3); doors
            # such as the car boot hinge around a horizontal, not vertical axis.
            u, _, v = np.linalg.svd(rot)
            rot = u @ v
            x, y, z, angle = axis_angle(rot)
            axis = np.array([x, y, z])
        elif e:
            angle = math.radians(e[-1][2] - e[0][2])
        return dx, angle, axis

    def drop_offset(definition):
        # Inventory uses a separate camera-space drop point for long planks.
        return (
            (
                facing(cam_go).T
                @ (
                    model(tid[ref(definition, "dropPoint")])[:3, 3]
                    - model(cam_go)[:3, 3]
                )
            )
            .round(7)
            .tolist()
        )

    for g in sorted(nodes):
        k = path(g)
        item = {"Objects/GrannyVase": "Vase", "Objects/RegularVase": "Vase2"}.get(k)
        if g == 516:
            item = "SpiderKey"
            forced.add(g)
        if g == 1380:
            item = "Screwdriver"
        spawn = []
        # The melon has an unread ItemSeedData record, but its PC preset component,
        # Inventory definition and MelonContainItem reference identify it unambiguously.
        name = "Melon" if g == 4583 else item_data.get(g, {}).get("itemName")
        if g in item_slots and name in (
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
            "WheelCrank",
            "WPKey",
            "PlayKey",
            "BirdSeed",
            "RedCog",
            "OrangeCog",
            "Melon",
            "Book",
        ):
            item = name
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
                starts_hidden=(g == 516),
                # Unity world units in the PC camera axes, not scaled local units.
                drop_offset=drop_offset(definition),
                spawn=spawn,
                spawn_turn=[
                    axis_angle(
                        facing(tid[ref(item_slots[g], f"Position{label}_P{i}")])
                        @ facing(g).T
                    )
                    for i in range(1, 6)
                    for label in ("Main", "Extra")
                ]
                if spawn
                else [],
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
                "CabinetOldHouseClosed",
                "Baklucka",
                "PlayHouseDoor",
            )
        ):
            a = anim[g]
            ptr = a["OpenAnimation"]
            clip = clips[f"{ptr['m_FileID']}/{ptr['m_PathID']}"]
            dx, angle, axis = hinge(g, clip)
            if np.linalg.norm(dx) < 0.001 and abs(angle) < 0.001:
                continue
            kind = "drawer" if "Drawer" in a["ClosedName"] else "door"
            needs = {
                "SmallDoorRemote": 24,
                "BakluckaLocked": 9,
                "PlayHouseDoorLocked": 23,
            }.get(nodes[g]["name"], 0)
            add(
                g,
                kind,
                "Drawer" if kind == "drawer" else "Door",
                open_shift=dx.round(6).tolist(),
                open_angle=angle,
                open_axis=axis.tolist(),
                seconds=a["OpeningTimer"],
                needs=needs,
            )
    for g, id, k, name, needs in [
        (ref(puzzles, "SafeDoorAnim"), 1709, "safe", "Safe", 27),
        (145, 1556, "door", "Back door", 0),
    ]:
        clip = clips[f"2/{id}"]
        dx, angle, axis = hinge(g, clip)
        add(
            g,
            k,
            name,
            needs=needs,
            open_axis=axis.tolist(),
            open_angle=angle,
            open_shift=dx.tolist(),
            seconds=clip["q"][""][-1][0],
        )
    for g, kind, name, group, tid_required in [
        (90, "plate", "Rusty plate", 1, 0),
        (1587, "plate", "Vent cover", 2, 0),
        *[(g, "bolt", "Screw", 1, 28) for g in (236, 348)],
        *[(g, "bolt", "Screw", 2, 28) for g in (106, 706, 790, 799)],
    ]:
        add(g, kind, name, group=group, needs=tid_required)
    add(ref(puzzles, "AtticCable"), "fan_wire", "Fan cable", needs=2)
    add(ref(puzzles, "FanCollider"), "fan", "Attic fan")
    add(4062, "exit", "Front door")

    def pose_track(g, clip, path=""):
        par = nodes[g]["parent"]
        return track(clips[f"2/{clip}"], path, model(par), facing(par), nodes[g])

    def keyed(go, clip):
        src = clips[f"2/{clip}"]
        par = nodes[go]["parent"]
        return track(
            {"name": src["name"], "tracks": src.get("tracks", src)},
            "",
            model(par),
            facing(par),
            nodes[go],
        )

    # DoorRay targets 9 and 11 are distinct from CarHide and the locked
    # boot: a rigid passenger door and the dashboard lid behind it.
    add(640, "passenger_door", "Passenger door")
    add(1132, "glove_lid", "Glove compartment", **keyed(1132, 1678))
    # DoorRay.Update case 0xf: play MicroDoorOpen once and spawn the
    # investigation noise at NoiseSPWMicro, not at the player or pickup.
    _, _, door_ray = component("DoorRay")
    assert (
        clips["2/1584"]["name"] == "MicroDoorOpen"
        and nodes[1331]["name"] == "MicroDoor"
    )
    add(
        1331,
        "microwave",
        "Microwave door",
        open_noise=refpos(door_ray, "NoiseSPWMicro"),
        **keyed(1331, 1584),
    )
    physics = json.loads((PC / "physics.json").read_text())
    cabinet = cabinet_puzzle(
        add,
        owner,
        forced,
        keyed,
        model,
        facing,
        tid,
        cam_go,
        puzzles,
        pick,
        comps,
        physics,
    )
    for go, kind in [(1518, "cellar_gate"), (1559, "cellar_wheel")]:
        add(
            go,
            kind,
            "Cellar grille" if go == 1518 else "Fitted wheel crank",
            starts_hidden=go == 1559,
            **pose_track(go, 1634, nodes[go]["name"]),
        )
    forced.add(1559)
    add(1226, "wheel_socket", "Fit wheel crank", needs=defs["WheelCrank"]["itemInt"])
    add(150, "window", "Climb through window", **pose_track(150, 1656))
    # The original inventory and mechanism stand-ins are different objects.
    for g, kind, label, need in [
        (114, "feed", "Bird seed plate", 5),
        (4, "melon_slot", "Place melon", 20),
        (813, "gear_slot", "Fit cogwheel", 0),
        (1100, "secret_switch", "Button", 0),
    ]:
        add(g, kind, label, needs=need)
    add(1219, "nest", "Crow's cage", **pose_track(1219, 1475))
    crow = component("CrowManage")[2]
    add(ref(crow, "ColliderPickUp"), "nest_guard", "Crow’s nest")
    forced.add(ref(crow, "ColliderPickUp"))
    for g, kind, clip in (
        (182, "crow_nest", 0),
        (ref(crow, "FlyToFood"), "crow_out", 1501),
        (ref(crow, "BirdEat"), "crow_eating", 0),
        (ref(crow, "FlyToNest"), "crow_back", 1491),
    ):
        add(
            g,
            kind,
            "Crow",
            starts_hidden=kind != "crow_nest",
            **(pose_track(257, clip) if clip else {}),
        )
    add(945, "toy_lid", "Cogwheel compartment", **pose_track(945, 1694, "Lucka"))
    for g, kind, label in [
        (113, "bird_food", "Bird seed"),
        (595, "melon_placed", "Melon"),
        (985, "melon_cut", "Cut melon"),
        (948, "gear_red", "Red cogwheel"),
        (947, "gear_orange", "Orange cogwheel"),
    ]:
        forced.add(g)
        kw = pose_track(g, 1694, nodes[g]["name"]) if kind.startswith("gear_") else {}
        add(g, kind, label, starts_hidden=True, **kw)
    for g, kind in [(584, "blade"), (582, "cutter"), (585, "cutter_base")]:
        add(g, kind, "Melon cutter", **pose_track(g, 1677, nodes[g]["name"]))
    dx, angle, axis = hinge(893, clips["2/1621"])
    add(
        893,
        "secret_panel",
        "Secret door",
        open_shift=dx.tolist(),
        open_axis=axis.tolist(),
        open_angle=angle,
        seconds=0.7,
    )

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

    def trigger_box(g):
        hit = next(
            c
            for c in comps.values()
            if c[1] == g and c[0] == "BoxCollider" and c[2] and c[3]
        )
        xform = model(g).copy()
        xform[:3, 3] += xform[:3, :3] @ np.asarray(hit[4])
        return {
            "inv": np.linalg.inv(xform)[:3].tolist(),
            "half": (np.asarray(hit[5:8]) * 0.5).tolist(),
        }

    wheel = clips["2/1644"]
    wheel_track = {"name": wheel["name"], "tracks": {"q": wheel["rotation"], "p": {}}}
    par = nodes[1510]["parent"]
    add(
        1510,
        "cellar_vent",
        "Cellar vent",
        trigger=trigger_box(324),
        **track(wheel_track, "", model(par), facing(par), nodes[1510]),
    )
    triggers = [trigger_box(g) for g in field_rows("TriggerMomCrawl")]
    add(175, "book_switch", "Bookshelf switch")
    add(659, "book_stand", "Book stand", needs=6)
    for g, label, role in [
        (ref(puzzles, "BookPlaced"), "Book", "book_placed"),
        (177, "Mother", "mom_crawl"),
        (1636, "Mother", "mom_hang"),
    ]:
        add(g, role, label, starts_hidden=g != 1636)
        if role == "book_placed":
            forced.add(g)
    add(168, "book_lever", "Bookshelf switch", **pose_track(168, 1637))
    add(578, "bookshelf", "Bookshelf", **pose_track(578, 1474))
    add(1588, "cellar_hatch", "Spider cellar hatch", needs=36, **pose_track(1588, 1690))
    # Assign compartments at bake time using the PC trigger volumes, not a
    # radius around the visible item or a hard-coded reward per difficulty.
    boxes = {
        name: trigger_box(go)
        for name, go in (("melon", 6824), ("toy", 6384), ("nest", 8112))
    }

    def contains(box, point):
        return (np.abs(np.asarray(box["inv"]) @ [*point, 1]) <= box["half"]).all()

    melon = component("MelonContainItem")[2]
    for p in props:
        if not p.get("spawn"):
            continue
        p["slots"] = [
            next((name for name, box in boxes.items() if contains(box, pos)), "free")
            for pos in p["spawn"]
        ]
        if "melon" in p["slots"]:
            key = {15: "PDKey", 16: "MasKey", 23: "PlayHouse"}[p["item_id"]]
            g = tid[ref(melon, key)]
            p["melon_drop"] = [
                model(g)[:3, 3].round(6).tolist(),
                axis_angle(facing(g) @ facing(p["go"]).T),
            ]
    rigidbodies = json.loads((PC / "rigidbodies.json").read_text())
    # PickRay.Update targets 9/10 (PlankAttic and PlankaOH) require the
    # active hammer hand. Only BreakPlank turns this particular fixed board
    # into a loose Item. It uses the same Inventory.Plank definition in both rooms.
    hammer, plank = defs["Hammer"], defs["Plank"]
    assert ref(pick, "H_HA") == ref(hammer, "handObject")
    boards = field_rows("PlankFall")
    assert len(boards) == 6
    for g, fields_ in sorted(boards.items()):
        assert nodes[g]["name"] in ("PlankAttic", "PlankaOH") and enabled(g)
        assert rigidbodies[str(g)][3:6] == [True, True, 0]
        assert ref(fields_, "BreakSound") == 1978
        add(
            g,
            "nailed_board",
            plank["textHighlighted"],
            needs=hammer["itemInt"],
            item_id=plank["itemInt"],
            drop_offset=drop_offset(plank),
            # The baked vertices already include the board's scene rotation.
            # Rotate them into DropPointPlank's frame in camera coordinates.
            drop_turn=axis_angle(
                facing(cam_go).T @ facing(tid[ref(plank, "dropPoint")]) @ facing(g).T
            ),
        )
    for g, data in field_rows("KickHatch").items():
        mass, drag, _, gravity, kinematic, constraints = rigidbodies[str(g)]
        if not (mass > 0 and gravity and kinematic and drag == 0 and constraints == 0):
            raise ValueError(f"Unexpected loose hatch body on {g}")
        add(
            g,
            "kick",
            "Passage hatch",
            trigger=trigger_box(g),
            # FixedUpdate applies +world-X force to the released body, then
            # stops driving it at the displacement limit. It is not a clip.
            kick=[data["MoveLimit"], data["MoveSpeed"] / mass],
        )
    push_names = {
        "CardBoard": "Cardboard box",
        "WoodenBox": "Wooden box",
        "WoodenBox (1)": "Wooden box",
        "WoodenBox (2)": "Wooden box",
        "ChairBedroom": "Chair",
    }
    for g, n in nodes.items():
        rb = rigidbodies.get(str(g))
        if (
            n["name"] in push_names
            and in_stage(g)
            and enabled(g)
            and rb
            and rb[3]
            and not rb[4]
        ):
            add(g, "push", push_names[n["name"]])
    # The fuse-box cover is a separate TriggerFall prop, not the wire itself.
    add(940, "cover", "Fuse box cover")
    add(1116, "winch", "Well crank socket", needs=7)
    handle = ref(puzzles, "WinchHandleThere")
    add(handle, "crank", "Winch handle")
    forced.add(handle)
    bucket = ref(puzzles, "Hink")
    seconds = (puzzles["ScaleBarbWire"] - puzzles["MaxBarbScale"]) / puzzles[
        "SpeedBarbWireScaleSpeed"
    ]
    rise = model(nodes[bucket]["parent"])[:3, 1] * puzzles["HinkGetSpeed"] * seconds
    add(bucket, "bucket", "Well bucket", open_shift=rise.tolist(), seconds=seconds)
    add(granny, "enemy", "Granny")
    assert len(props) <= 192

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
                im = Image.open(
                    PC
                    / (
                        {
                            -1: "actor.webp",
                            -2: "crawl0.webp",
                            -3: "crawl1.webp",
                            -4: "crow0.webp",
                        }[i]
                    )
                ).convert("RGBA")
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
    ids = {p.get("item_id"): i for i, p in enumerate(props) if "item_id" in p}
    hands = {
        ref(d, "handObject"): ids[d["itemInt"]]
        for d in defs.values()
        if d["itemInt"] in ids
    }
    hand_root = nodes[next(iter(hands))]["parent"]
    # Loaded/unloaded hand and world meshes are distinct PC renderers.
    hands.update(dict.fromkeys((1282, 1025, 870), cabinet["bow"]))
    special_pose = {297: -3, 1025: -4, 870: -4, 644: -5, 1117: -6}
    local = np.linalg.inv(model(hand_root))

    @cache
    def hand(g):
        return hands.get(g) or (
            hand(nodes[g]["parent"]) if nodes[g]["parent"] and nodes[g]["on"] else None
        )

    instance_count = 0
    for g, on, rows, draws in d["instances"]:
        held = hand(g)
        if (not held and not include(g)) or not any(
            v[2] for v in render_state.get(g, [])
        ):
            continue
        instance_count += 1
        m = np.asarray(rows).reshape(3, 4)
        if held:
            m = (local @ np.vstack((m, [0, 0, 0, 1])))[:3]
        s3 = m[:, :3]
        normal = np.linalg.pinv(s3).T
        prop = held or parent_owner(g)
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
            v["tile"][:, 3] = int(bool(held))
            v["tint"][:, :3] = (
                (255 * np.clip(np.array(tint[:3])[None, :] * lit[:, None], 0, 1))
                .round()
                .astype("u1")
            )
            v["tint"][:, 3] = round(255 * np.clip(tint[3], 0, 1))
            center = (pos.min(axis=0) + pos.max(axis=0)) * 0.5
            chunks[
                t // 64,
                prop,
                special_pose.get(g, -2 if held else -1),
                *np.floor(center / 18).astype(int),
            ].append((v, ii))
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
    book, drawn = book_room(
        PC, nodes, model, path, tid, np.array(refpos(controller, "PositionSpawnMom"))
    )
    book["triggers"] = triggers
    for go, phase, slot, p, n, uv, idx in drawn + crow_rigs(PC, model, tid):
        tile_id = tile(-2 - slot)
        v = np.zeros(len(p), OUT)
        v["p"] = p
        v["uv"] = uv
        v["tile"][:, :3] = [tile_id % 8, tile_id % 64 // 8, owner[go]]
        v["tint"][:, :3] = (
            255 * (0.62 + 0.32 * np.clip(n @ light, -0.25, 1.0))[:, None]
        ).astype("u1")
        v["tint"][:, 3] = 255
        chunks[tile_id // 64, owner[go], phase, 0, 0, 0].append((v, idx))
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
    cabinet_colliders = {props[i]["go"] for i in [cabinet["bow"], *cabinet["darts"]]}
    for id, c in comps.items():
        ty, g = c[:2]
        if (
            ty
            not in ("BoxCollider", "MeshCollider", "SphereCollider", "CapsuleCollider")
            or (not c[2] and g not in cabinet_colliders)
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
            # Keep the PC layer and object on each collider, including static mesh faces.
            rec["owner"] = owner_id | (nodes[g]["layer"] << 8) | (g << 13)
            triangles.append(rec)
    collision = np.concatenate(triangles)
    (root / "collision.bin").write_bytes(collision.tobytes())
    forward = model(player)[:3, 2]
    crouch = clips["2/1599"]
    height, center = (
        crouch["float"][axis][-1][1] for axis in (":m_Height", ":m_Center.y")
    )
    root_change = (height / 2 - center) - (ctrl[6] / 2 - ctrl[4][1])
    camera = crouch["p"]["CameraShakeAnim"]
    dy = root_change + camera[-1][2] - camera[0][2]
    source = {
        "go": player,
        "feet": foot.tolist(),
        "yaw": math.atan2(forward[0], forward[2]),
        "eye": float(model(cam_go)[1, 3] - foot[1]),
        "radius": ctrl[5] * scale,
        "height": ctrl[6] * scale,
        "crouch_height": height * scale,
        "crouch_eye": float(model(cam_go)[1, 3] - foot[1] + dy * scale),
        "stance_seconds": camera[-1][0],
        "step": ctrl[7] * scale,
        "skin": ctrl[9] * scale,
        "slope_deg": ctrl[8],
        "speed": pc["moveSpeed"],
        "fall_speed": pc["FallSpeed"],
        "pitch_limits": [pc["minXRotation"], pc["maxXRotation"]],
        "reach": pick["RaycastDis"],
        "drop_speed": pick["DropForceItem"],
        "pick_mask": pick["LayersIncluded"]["m_Bits"],
        "body_mask": json.loads((PC / "physics.json").read_text())["matrix"][
            nodes[player]["layer"]
        ],
    }

    def anchor(mat):
        direction = mat[:3, 2]
        return [*mat[:3, 3].round(6).tolist(), math.atan2(direction[0], direction[2])]

    jump = component("WindowJumping")[2]
    zones = []
    for cls in ("BedHide", "CarHide"):
        for g, data in field_rows(cls).items():
            zones.append(
                {
                    "name": "Hide under bed" if cls == "BedHide" else "Hide in car",
                    **trigger_box(g),
                    "camera": anchor(model(ref(data, "CamInside"))),
                    "outside": anchor(model(tid[ref(data, "PlayerNewPos")])),
                    "cooldown": data["MaxAgain"],
                }
            )
    info = {
        "zones": zones,
        "book": book,
        "root_above_feet": float(model(player)[1, 3] - foot[1]),
        "window": {
            "inside": anchor(model(tid[ref(jump, "PosInside")])),
            "outside": anchor(model(tid[ref(jump, "PosOutside")])),
            "out_seconds": jump["Timer1"],
            "in_seconds": jump["Timer2"],
        },
        "format": 7,
        "cabinet": cabinet,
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
