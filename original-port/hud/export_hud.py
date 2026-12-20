"""Trace the level1 HUD through the shipped GameObjects, PPtrs and UnityEvents.
Use original sprite pixels, never a similarly named image from a texture dump.
"""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import UnityPy
from UnityPy.classes import PPtr
from UnityPy.exceptions import TypeTreeError
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator

ROOTS = {"Mobile_Port", "MainUIElements", "CarControls", "BedButtonsParent"}
GRAPHICS = {
    "Image",
    "RawImage",
    "Text",
    "TextMeshProUGUI",
    "Outline",
    "Shadow",
    "CanvasScaler",
    "GraphicRaycaster",
    "Button",
    "EventTrigger",
}


def vec(v, axes):
    return [getattr(v, a) for a in axes]


def ptr(file, ref):
    return PPtr(
        m_FileID=ref["m_FileID"], m_PathID=ref["m_PathID"], assetsfile=file
    ).deref()


def identity(o):
    return {"file": Path(o.assets_file.name).name, "id": o.path_id, "type": o.type.name}


def reference(file, ref):
    if not ref or ref["m_PathID"] == 0:
        return None
    o = ptr(file, ref)
    result = identity(o)
    if o.type.name == "MonoBehaviour":
        head = o.parse_monobehaviour_head()
        script = head.m_Script.deref_parse_as_object()
        result["class"] = ".".join(
            v for v in (script.m_Namespace, script.m_ClassName) if v
        )
        result["gameObject"] = head.m_GameObject.m_PathID
    else:
        result["name"] = o.peek_name()
    return result


def extract(root, dlls, out):
    data = root / "Granny Legacy_Data"
    env = UnityPy.load(str(data / "level1"))
    level = env.file
    gen = TypeTreeGenerator(level.unity_version)
    gen.load_local_dll_folder(str(dlls))
    env.typetree_generator = gen
    transforms = {}
    nodes = {}
    heads = {}
    paths = {}
    for o in level.objects.values():
        ty = o.type.name
        if ty == "GameObject":
            d = o.read()
            nodes[o.path_id] = {
                "name": d.m_Name,
                "activeSelf": bool(d.m_IsActive),
                "components": [],
            }
        elif ty in ("RectTransform", "Transform"):
            transforms[o.path_id] = o.read()
    for tid, d in transforms.items():
        go = d.m_GameObject.m_PathID
        node = nodes[go]
        parent = transforms.get(d.m_Father.m_PathID)
        node.update(
            transform=tid,
            parent=parent.m_GameObject.m_PathID if parent else 0,
            scale=vec(d.m_LocalScale, "xyz"),
            rotation=vec(d.m_LocalRotation, "xyzw"),
            position=vec(d.m_LocalPosition, "xyz"),
            children=[
                transforms[c.m_PathID].m_GameObject.m_PathID for c in d.m_Children
            ],
        )
        if hasattr(d, "m_AnchorMin"):
            node["rect"] = {
                k: vec(getattr(d, "m_" + k), "xy")
                for k in (
                    "AnchorMin",
                    "AnchorMax",
                    "AnchoredPosition",
                    "SizeDelta",
                    "Pivot",
                )
            }

    def path(i):
        if i not in paths:
            paths[i] = (
                (*path(nodes[i]["parent"]), nodes[i]["name"])
                if nodes[i]["parent"]
                else (nodes[i]["name"],)
            )
        return paths[i]

    for o in level.objects.values():
        if o.type.name == "MonoBehaviour":
            h = o.parse_monobehaviour_head()
            sc = h.m_Script.deref_parse_as_object()
            heads[o.path_id] = (h, sc)
    selected = {i for i in nodes if path(i)[0] == "UI_Elements"}
    # Include out-of-subtree buttons, if any, and flag them rather than assuming every button lives under this root.
    others = [
        h.m_GameObject.m_PathID
        for h, s in heads.values()
        if s.m_ClassName == "Button" and h.m_GameObject.m_PathID not in selected
    ]
    selected.update(others)
    sprites = {}
    errors = []
    bindings = []
    counts = Counter()
    out.mkdir(parents=True)
    (out / "sprites").mkdir()

    def image(ref, gameplay):
        if not ref["m_PathID"]:
            return None  # Authored null (e.g. solid-color Image), not missing artwork.
        o = ptr(level, ref)
        asset = identity(o)
        name = f"{asset['file']}--{o.path_id}.png"
        if name not in sprites:
            if o.type.name not in ("Texture2D", "Sprite"):
                raise ValueError("Expected a Sprite or Texture2D")
            art = o.read()
            im = art.image
            im.save(out / "sprites" / name, "PNG")
            asset.update(
                name=art.m_Name,
                pixels=list(im.size),
                sha256=hashlib.sha256(
                    (out / "sprites" / name).read_bytes()
                ).hexdigest(),
                gameplay=False,
            )
            sprites[name] = asset
        if gameplay:
            sprites[name]["gameplay"] = True
        return "sprites/" + name

    for cid, (h, s) in heads.items():
        go = h.m_GameObject.m_PathID
        typ = s.m_ClassName
        if go not in selected or typ not in GRAPHICS:
            continue
        gameplay = len(path(go)) > 1 and path(go)[1] in ROOTS
        record = {"id": cid, "class": typ, "enabled": bool(h.m_Enabled)}
        nodes[go]["components"].append(record)
        counts[typ] += 1
        try:
            d = level.objects[
                cid
            ].read_typetree()  # byte-count checked; generator from this exact release
            if typ in ("Image", "RawImage"):
                key = "m_Sprite" if typ == "Image" else "m_Texture"
                record["imageRef"] = d[key]
                record["png"] = image(d[key], gameplay)
                record.update(
                    {
                        k: v
                        for k, v in d.items()
                        if k
                        in (
                            "m_Color",
                            "m_RaycastTarget",
                            "m_Type",
                            "m_FillMethod",
                            "m_FillOrigin",
                            "m_FillAmount",
                            "m_PreserveAspect",
                            "m_UVRect",
                        )
                    }
                )
            elif typ == "Button":
                events = d["m_OnClick"]["m_PersistentCalls"]["m_Calls"]
                calls = []
                for e in events:
                    calls.append(
                        {
                            "target": reference(level, e["m_Target"]),
                            "method": e["m_MethodName"],
                            "mode": e["m_Mode"],
                            "state": e["m_CallState"],
                            "arguments": e["m_Arguments"],
                        }
                    )
                record.update(
                    onClick=calls,
                    targetGraphic=reference(level, d["m_TargetGraphic"]),
                    interactable=d["m_Interactable"],
                    transition=d["m_Transition"],
                    colors=d["m_Colors"],
                    stateSprites={
                        k: image(v, gameplay) for k, v in d["m_SpriteState"].items()
                    },
                )
                bindings.append(
                    {
                        "go": go,
                        "path": "/".join(path(go)),
                        "gameplay": gameplay,
                        "methods": [
                            f"{(e['target'] or {}).get('class', '?')}.{e['method']}"
                            for e in calls
                            if e["state"] and e["method"]
                        ],
                    }
                )
            elif typ in ("Text", "TextMeshProUGUI"):
                record.update(
                    {
                        k: v
                        for k, v in d.items()
                        if k
                        in (
                            "m_Text",
                            "m_text",
                            "m_Color",
                            "m_fontSize",
                            "m_fontStyle",
                            "m_fontColor",
                            "m_HorizontalAlignment",
                            "m_VerticalAlignment",
                            "m_RaycastTarget",
                            "m_FontData",
                        )
                    }
                )
                record["font"] = reference(
                    level, d.get("m_fontAsset") or d.get("m_FontData", {}).get("m_Font")
                )
                record["fontMaterial"] = reference(level, d.get("m_sharedMaterial"))
            else:
                record["fields"] = {
                    k: v
                    for k, v in d.items()
                    if k not in ("m_Script", "m_Name", "m_GameObject", "m_Enabled")
                }
        except (
            AssertionError,
            KeyError,
            IndexError,
            ValueError,
            OSError,
            RuntimeError,
            EOFError,
            TypeError,
            TypeTreeError,
        ) as e:
            record["unresolved"] = f"{type(e).__name__}: {str(e)[:300]}"
            errors.append(
                {
                    "path": "/".join(path(go)),
                    "class": typ,
                    "id": cid,
                    "reason": record["unresolved"],
                }
            )
    for o in level.objects.values():
        if o.type.name == "Canvas":
            d = o.read_typetree()
            go = d["m_GameObject"]["m_PathID"]
            if go in selected:
                nodes[go]["components"].append(
                    {"class": "Canvas", "id": o.path_id, "fields": d}
                )
    result = {
        "source": "granny-legacy-rust-v1.0.3.zip",
        "zip_sha256": "b1e05088f85beab1eb65afa9cef7d27172cc9860d17fbdf9de8f29d437088b99",
        "scene": "level1",
        "unity": level.unity_version,
        "nodes": {i: {**nodes[i], "path": "/".join(path(i))} for i in sorted(selected)},
        "bindings": bindings,
        "sprites": sprites,
        "component_counts": dict(counts),
        "outside_root_buttons": others,
        "errors": errors,
    }
    (out / "hud.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1, allow_nan=False) + "\n"
    )
    game = [b for b in bindings if b["gameplay"]]
    print(
        f"::notice title=Original level1 HUD::{counts['Button']} Buttons, {counts['Image']} Images, {len(sprites)} unique assigned images; {len(game)} gameplay Buttons; {len(errors)} component read errors."
    )
    for b in game:
        print(
            f"::notice title={b['path']}::{', '.join(b['methods']) or 'No enabled serialized onClick call; runtime binding not established.'}"
        )
    if errors:
        print("::warning title=Unresolved HUD records::" + str(errors[:3])[:1300])
    if not all(any(path(i)[:2] == ("UI_Elements", r) for i in selected) for r in ROOTS):
        raise ValueError("Missing original gameplay HUD group")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("root", "dlls", "out"):
        p.add_argument(k, type=Path)
    a = p.parse_args()
    extract(a.root, a.dlls, a.out)
