"""Project collision filters and short sounds for actual authored interactions.
Only consumes known members of the ZIP already verified by unpack.py in this job.
"""

import json
import shutil
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

import imageio_ffmpeg
import UnityPy


def extract(archive, root, out):
    data = root / "Granny Legacy_Data"
    out.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(archive) as z:
        for name in ("globalgamemanagers", "sharedassets1.resource"):
            with (
                z.open("granny-legacy-rust-v1.0.3/Granny Legacy_Data/" + name) as src,
                (data / name).open("wb") as dst,
            ):
                shutil.copyfileobj(src, dst)
    env = UnityPy.load(str(data / "globalgamemanagers"))
    objects = env.file.objects.values()
    phys = next(o for o in objects if o.type.name == "PhysicsManager").read()
    tag = next(o for o in objects if o.type.name == "TagManager").read()
    matrix = phys.m_LayerCollisionMatrix
    if len(matrix) == 128:
        matrix = list(struct.unpack("<32I", bytes(matrix)))
    assert len(matrix) == 32
    filters = {
        "layers": list(tag.layers or []),
        "matrix": [v & 0xFFFFFFFF for v in matrix],
        "gravity": phys.m_Gravity.y,
        "queries_hit_backfaces": phys.m_QueriesHitBackfaces,
    }

    print("::notice title=Player collider filter::" + str(filters)[:2300])
    env = UnityPy.load(str(data / "level1"))
    sf = env.file
    assets = env.load_file(str(data / "sharedassets1.assets"))
    # PickRay.DartShoot is a sharedassets1 prefab, not the level1 GameObject
    # with the same path ID. Keep its simulated Rigidbody settings for the game.
    for obj in assets.objects.values():
        if obj.type.name != "Rigidbody":
            continue
        rigid = obj.read()
        if rigid.m_GameObject.m_PathID == 2629:
            filters["cabinet_dart"] = {
                "mass": rigid.m_Mass,
                "drag": rigid.m_Drag,
                "gravity": bool(rigid.m_UseGravity),
                "kinematic": bool(rigid.m_IsKinematic),
            }
            break
    if "cabinet_dart" not in filters:
        raise ValueError("Missing original cabinet dart Rigidbody")
    (out / "physics.json").write_text(json.dumps(filters, indent=2))
    bodies = {}
    animations = {}
    for obj in sf.objects.values():
        if obj.type.name == "Rigidbody":
            b = obj.read()
            bodies[b.m_GameObject.m_PathID] = [
                b.m_Mass,
                b.m_Drag,
                b.m_AngularDrag,
                bool(b.m_UseGravity),
                bool(b.m_IsKinematic),
                b.m_Constraints,
            ]
        if obj.type.name == "Animation":
            a = obj.read()
            animations[a.m_GameObject.m_PathID] = [
                [p.m_FileID, p.m_PathID] for p in a.m_Animations
            ]
    (out / "rigidbodies.json").write_text(json.dumps(bodies, separators=(",", ":")))
    (out / "animations.json").write_text(json.dumps(animations, separators=(",", ":")))
    print(
        "::notice title=Original bodies::"
        + str({g: bodies.get(g) for g in (89, 1321, 575, 940, 1485, 149, 426)})
    )
    tracks = {
        "HouseDay": 1954,
        "HouseVaseImpact": 1796,
        "HouseHatch": 1933,
        "HousePlank": 1978,  # PlankFall.BreakSound / HandlePuzzles.SmashPlank
        "HouseCutter": 2065,
        "HouseCrow": 2048,
        "HouseCabinetPickup": 2063,
        "HouseCabinetLoad": 1915,
        "HouseCabinetUse": 1896,
        "HouseCan": 1912,
        "HouseCarImpact": 1853,  # SoundTrigger on the released passenger door
        "HouseTarget": 1781,
        "HousePickup": 1955,
        "HouseKey": 1837,
        "HouseDoor": 1757,
        "HouseClose": 2075,
        "HouseDrawer": 2008,
        "HouseLock": 1812,
        "HouseUnlock": 2014,
        "HouseCode": 1844,
        "HouseScrew": 2132,
        "HouseVoice": 1958,
    }
    seen = sf.objects[24039].read().m_audioClip
    if seen and seen.m_FileID == 2:
        tracks["HouseSpotted"] = seen.m_PathID
    # VentTriggerPush.SoundVent and EnemyController.MomPutDownSound point
    # to scene objects; resolve the linked AudioSource, not a similar filename.
    for obj in sf.objects.values():
        if obj.type.name == "AudioSource":
            source = obj.read()
            name = {
                1179: "HouseVent",
                304: "HouseBook",
                640: "HouseCarDoor",
                1132: "HouseGlove",
            }.get(source.m_GameObject.m_PathID)
            if name and source.m_audioClip and source.m_audioClip.m_FileID == 2:
                tracks[name] = source.m_audioClip.m_PathID
    directory = out / "sound"
    directory.mkdir(exist_ok=True)
    bank = {}

    for name, id in tracks.items():
        obj = assets.objects[id]
        assert obj.type.name == "AudioClip"
        clip = obj.read()
        wav = next(iter(clip.samples.values()))
        subprocess.run(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-loglevel",
                "error",
                "-y",
                "-i",
                "pipe:0",
                "-ac",
                "1",
                "-ar",
                "24000",
                "-codec:a",
                "libmp3lame",
                "-q:a",
                "4",
                str(directory / (name + ".mp3")),
            ],
            input=wav,
            check=True,
        )
        bank[name] = [id, clip.m_Name]
    (out / "house-audio.json").write_text(json.dumps(bank, indent=2))
    print("::notice title=PC house audio::" + str(bank))


if __name__ == "__main__":
    extract(*map(Path, sys.argv[1:4]))
