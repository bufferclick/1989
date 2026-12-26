"""Recover open/close clip endpoints of the scene's animated cupboards, doors
and drawers. These local values are authored in the clip's own parent space.
"""

import gzip
import json
from pathlib import Path


def collect(env, root, out):
    scene = json.loads(
        gzip.decompress(
            (
                Path(__file__).resolve().parents[2]
                / "docs/pc-reference/gameplay/level1.json.gz"
            ).read_bytes()
        )
    )
    banks = {
        i: env.load_file(str(root / "Granny Legacy_Data" / name))
        for i, name in [(2, "sharedassets1.assets"), (3, "sharedassets0.assets")]
    }
    # Exact CrouchHolder Animation component references (the component id is
    # not its GameObject id); camera and controller are animated separately.
    extra = set()
    for k, c in scene["components"].items():
        if c[0] == "MonoBehaviour" and c[2] == "CrouchHolder":
            f = scene["fields"][k]
            extra.update(f[n]["m_PathID"] for n in ("Cam", "Anim"))
    ids = set()
    for k, v in scene["components"].items():
        if v[0] == "MonoBehaviour" and v[2] == "AnimatedStuff":
            data = scene["fields"].get(k, {})
            for key in ("OpenAnimation", "CloseAnimation"):
                ptr = data.get(key, {})
                if ptr.get("m_FileID") in banks:
                    ids.add((ptr["m_FileID"], ptr["m_PathID"]))
    # Standalone Animation targets are not AnimatedStuff. Keep the authored
    # tracks for the back door, safe, window and utility mechanisms, too.
    level = env.load_file(str(root / "Granny Legacy_Data/level1"))
    for o in level.objects.values():
        if o.type.name == "Animation":
            a = o.read()
            if o.path_id in extra or a.m_GameObject.m_PathID in (
                145,
                150,
                1260,
                945,
                251,  # prisonDoor and its two removable hinge pins
                249,
                512,
                8930,  # AtticDoorManage.Door, distinct from the spider-cellar hatch
                1331,  # DoorRay: MicroDoor, not an AnimatedStuff cupboard
                1132,  # dashboard glove compartment
                1298,  # car root, distinct from the interior camera
                527,  # hood
                578,
                893,
                1312,
                1087,
                1587,
                1588,
                1591,
                91,
                429,
                3555,
                5197,
                946,
                1510,
                1561,
                1635,
                583,
                1219,
                126,
                1100,
                734,
                1310,
                558,
                1211,
                257,
                168,
            ):
                ids.update(
                    (p.m_FileID, p.m_PathID)
                    for p in a.m_Animations
                    if p.m_FileID in banks
                )
    ends = {}
    for bank, id in sorted(ids):
        clip = banks[bank].objects[id].read()
        row = {"name": clip.m_Name}
        for k, axes, curves in [
            ("p", "xyz", clip.m_PositionCurves),
            ("q", "xyzw", clip.m_RotationCurves),
            ("e", "xyz", clip.m_EulerCurves or []),
        ]:
            row[k] = {
                v.path: [
                    [sample.time, *[getattr(sample.value, a) for a in axes]]
                    for sample in (v.curve.m_Curve[0], v.curve.m_Curve[-1])
                ]
                for v in curves
                if v.curve.m_Curve
            }
        if bank == 2 and id in (
            1634,
            1656,
            1677,
            1694,
            1475,
            1501,
            1491,
            1474,
            1690,
            1637,
            1583,
            1584,
        ):
            row["tracks"] = {
                kind: {
                    v.path: [
                        [sample.time, *[getattr(sample.value, a) for a in axes]]
                        for sample in v.curve.m_Curve
                    ]
                    for v in curves
                    if v.curve.m_Curve
                }
                for kind, axes, curves in [
                    ("p", "xyz", clip.m_PositionCurves),
                    ("q", "xyzw", clip.m_RotationCurves),
                ]
            }
        if bank == 2 and id in (1599, 1604, 1644):
            row["float"] = {
                f"{v.path}:{v.attribute}": [[k.time, k.value] for k in v.curve.m_Curve]
                for v in clip.m_FloatCurves
                if v.curve.m_Curve
            }
            row["rotation"] = {
                v.path: [
                    [k.time, k.value.x, k.value.y, k.value.z, k.value.w]
                    for k in v.curve.m_Curve
                ]
                for v in clip.m_RotationCurves
                if v.curve.m_Curve
            }
        ends[f"{bank}/{id}"] = row
    (out / "interior.json").write_text(json.dumps(ends, separators=(",", ":")))
    print(
        f"::notice title=Openable objects::{len(ends)} original interior AnimationClips with local endpoints."
    )
