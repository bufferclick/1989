"""Decode level1 object IDs, transforms, physics and authored behaviour fields.
Not an executable scene. Neither class names nor serialized fields are method bodies.
"""

import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path

import UnityPy
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
from unpack import DATA, RELEASE_SHA

GAMEPLAY = re.compile(
    r"player|mobilefps|firstperson|fpswalker|mouselook|pickray|granny|grandpa|door|escap|endgame|gam(e|ing)manager|^days$|wakeup|floorcreak|^objects?manager$|^handlepuzzles$|^enemycontroller$|animatedstuff|^eyes_|^hpa$|daymanager|item|seed|padlock|drawer|beartrap|crouch|hid(e|ing)|inventory|spawn|endcutscene|wintrigger|^carmanager$|carengine|stairs|windowjumping|^triggerfall$|guillotineanim|meloncut|crowmanage|kickhatch|explodingcoffinitemmanagement|stealdoorhit|screwdrivercan|screwdart|^elevator$|^pushsecretdoortrigger$|^atticspiderbutton$|^momcrawlhandle$|^triggermomcrawl$|^venttriggerpush$|^momactivation$|^soundtrigger$|^plankfall$|^plankplacementtrigger$|^triggerbrokefloor$|^sprintremovesitself$|^prisoncapturetrigger$",
    re.IGNORECASE,
)
NON_GAMEPLAY = re.compile(
    r"leaderboard|speedruncom|gamejolt|token|login|password|authenticat|encrypt|licen[cs]e|crypto|purchase",
    re.IGNORECASE,
)


def zipped(path, value):
    path.write_bytes(
        gzip.compress(
            json.dumps(
                value, separators=(",", ":"), ensure_ascii=False, allow_nan=False
            ).encode(),
            mtime=0,
        )
    )


def vector(v, axes="xyz"):
    return [round(getattr(v, axis), 7) for axis in axes]


def ref(ptr):
    return [ptr.m_FileID, ptr.m_PathID]


def run(root, out, dlls=None):
    env = UnityPy.load(str(root / DATA / "level1"))
    sf = env.file
    tr = {}
    nodes = {}
    comps = {}
    scripts = Counter()
    fields = {}
    missing = Counter()
    methods = set()
    for o in sf.objects.values():
        ty = o.type.name
        if ty not in ("GameObject", "Transform", "RectTransform"):
            continue
        d = o.read()
        if ty == "GameObject":
            nodes[o.path_id] = {
                "name": d.m_Name,
                "on": bool(d.m_IsActive),
                "layer": d.m_Layer,
                "tag": d.m_Tag,
            }
        else:
            tr[o.path_id] = d
    for tid, d in tr.items():
        parent = tr.get(d.m_Father.m_PathID)
        go = d.m_GameObject.m_PathID
        nodes[go].update(
            tid=tid,
            parent=parent.m_GameObject.m_PathID if parent else 0,
            p=vector(d.m_LocalPosition),
            q=vector(d.m_LocalRotation, "xyzw"),
            s=vector(d.m_LocalScale),
        )
    gen = TypeTreeGenerator(sf.unity_version)
    if dlls is None:
        gen.load_local_game(str(root))
    else:
        # Metadata-only assemblies describe serialized fields; never treat their
        # empty methods as recovered gameplay. Native bodies are handled separately.
        gen.load_local_dll_folder(str(dlls))
    bad_schemas = set()
    env.typetree_generator = gen
    for o in sf.objects.values():
        ty = o.type.name
        if ty == "MonoBehaviour":
            mb = o.parse_monobehaviour_head()
            cl = mb.m_Script.deref_parse_as_object()
            name = cl.m_ClassName
            key = cl.m_AssemblyName + "/" + name
            scripts[key] += 1
            comps[o.path_id] = [ty, mb.m_GameObject.m_PathID, name, mb.m_Enabled]
            if (
                (not GAMEPLAY.search(name) and name != "NavMeshSurface")
                or NON_GAMEPLAY.search(name)
                or (
                    cl.m_AssemblyName.removesuffix(".dll") != "Assembly-CSharp"
                    and name != "NavMeshSurface"
                )
            ):
                continue
            methods.add(name)
            try:
                if key in bad_schemas:
                    missing[name + ": missing field schema"] += 1
                    continue
                fullname = ".".join(s for s in (cl.m_Namespace, name) if s)
                try:
                    schema = gen.get_nodes_up(cl.m_AssemblyName, fullname)
                except (AssertionError, ValueError):
                    bad_schemas.add(key)
                    missing[name + ": missing field schema"] += 1
                    continue
                row = o.read_typetree(nodes=schema)
                fields[o.path_id] = {
                    k: v
                    for k, v in row.items()
                    if k not in ("m_GameObject", "m_Script", "m_Enabled", "m_Name")
                }
            except (
                AssertionError,
                RuntimeError,
                ValueError,
                TypeError,
                KeyError,
                EOFError,
            ) as exc:
                missing[name + ": " + type(exc).__name__] += 1
        elif ty in (
            "BoxCollider",
            "CapsuleCollider",
            "SphereCollider",
            "MeshCollider",
            "CharacterController",
            "Camera",
            "MeshFilter",
            "MeshRenderer",
            "SkinnedMeshRenderer",
            "NavMeshAgent",
        ):
            d = o.read()
            row = [ty, d.m_GameObject.m_PathID]
            comps[o.path_id] = row
            if ty.endswith("Collider") or ty == "CharacterController":
                row.extend([bool(d.m_Enabled), bool(d.m_IsTrigger)])
                if ty == "MeshCollider":
                    row.append(ref(d.m_Mesh))
                else:
                    row.append(vector(d.m_Center))
                    row.extend(
                        vector(d.m_Size) if ty == "BoxCollider" else [d.m_Radius]
                    )
                    if ty in ("CharacterController", "CapsuleCollider"):
                        row.append(d.m_Height)
                    if ty == "CharacterController":
                        row.extend([d.m_StepOffset, d.m_SlopeLimit, d.m_SkinWidth])
                    if ty == "CapsuleCollider":
                        row.append(d.m_Direction)
            if ty == "MeshFilter":
                row.append(ref(d.m_Mesh))
            if ty in ("MeshRenderer", "SkinnedMeshRenderer"):
                row.extend([bool(d.m_Enabled), [ref(m) for m in d.m_Materials]])
                if ty == "SkinnedMeshRenderer":
                    row.append(ref(d.m_Mesh))
            if ty == "Camera":
                row.extend(
                    [
                        bool(d.m_Enabled),
                        float(d.field_of_view),
                        float(d.near_clip_plane),
                        float(d.far_clip_plane),
                    ]
                )
            if ty == "NavMeshAgent":
                row.extend(
                    [
                        d.m_Radius,
                        d.m_Height,
                        d.m_Speed,
                        d.m_Acceleration,
                        d.m_AngularSpeed,
                        d.m_StoppingDistance,
                        d.m_BaseOffset,
                    ]
                )
    out.mkdir(parents=True, exist_ok=True)
    counts = Counter(o.type.name for o in sf.objects.values())
    idx = {
        "release_sha256": RELEASE_SHA,
        "unity_version": sf.unity_version,
        "level": "level1",
        "objects": len(nodes),
        "components": dict(counts.most_common()),
        "externals": [e.path for e in sf.externals],
        "roots": [v["name"] for v in nodes.values() if not v["parent"]],
        "gameplay_classes": sorted(methods),
        "script_instances": dict(sorted(scripts.items())),
        "decoded_field_instances": len(fields),
        "field_read_errors": dict(missing),
    }
    (out / "level-index.json").write_text(json.dumps(idx, indent=2) + "\n")
    zipped(
        out / "level1.json.gz", {"nodes": nodes, "components": comps, "fields": fields}
    )
    print(
        f"::notice title=PC level::{sf.unity_version}: {len(nodes)} game objects, {counts['MonoBehaviour']} behaviours, {len(methods)} targeted gameplay types, {len(fields)} field tables, {sum(missing.values())} unread. No Windows code executed."
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
