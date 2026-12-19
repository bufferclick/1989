"""Stage the separate lock, inventory and scene objects used by the cabinet puzzle."""

import numpy as np


def prepare(
    add, owner, forced, poses, model, facing, tid, camera, puzzles, pick, comps, physics
):
    def camera_offset(key):
        return (
            (
                facing(camera).T
                @ (model(tid[pick[key]["m_PathID"]])[:3, 3] - model(camera)[:3, 3])
            )
            .round(7)
            .tolist()
        )

    door, bow, tin, driver, steel, plate, latch = (
        91,
        puzzles["WeaponCrossbow"]["m_PathID"],
        1191,
        1380,
        624,
        1211,
        429,
    )
    darts = [v["m_PathID"] for v in puzzles["DartsWeapon"]]
    add(door, "cabinet", "Weapon cabinet", needs=45, **poses(door, 1643))
    add(bow, "cabinet_bow", "Crossbow", drop_offset=camera_offset("DropP"))
    add(tin, "screw_tin", "Screwdriver tin")
    add(steel, "steel_door", "Steel door", **poses(steel, 1562))
    add(plate, "steel_target", "Target plate", **poses(plate, 1714))
    add(latch, "steel_latch", "Steel door latch", **poses(latch, 1715))
    forced.update([bow, 1117, tin])
    for g in darts:
        add(g, "cabinet_dart", "Dart")
    axes = []
    for g in darts:
        collider = next(c for c in comps.values() if c[:2] == ["CapsuleCollider", g])
        assert not collider[2]
        axes.append((facing(g) @ np.eye(3)[collider[7]]).tolist())
    src = physics["cabinet_dart"]
    return {
        "door": owner[door],
        "bow": owner[bow],
        "tin": owner[tin],
        "driver": owner[driver],
        "steel": owner[steel],
        "target": owner[plate],
        "latch": owner[latch],
        "darts": [owner[g] for g in darts],
        "axes": axes,
        "offset": camera_offset("SpawnDart"),
        "speed": pick["ShootSpeed"],
        "mask": physics["matrix"][physics["layers"].index("Dart")],
        "gravity": physics["gravity"] if src["gravity"] else 0,
        "drag": src["drag"],
    }
