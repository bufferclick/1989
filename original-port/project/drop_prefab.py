"""Trace the DROP chain without opening a Unity scene: level1 inventory entry ->
integer slot -> actual ItemSpawn.Update field load -> referenced prefab child.
This is a serialized-data check, not a runtime or an animation/physics test.
"""

import argparse
import gzip
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from scene_links import HEADER, LINK

PORT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORT / "recovery"))
from method import REF, lookup


def slot_fields():
    """Resolve just the pinned 55-arm switch. Declaration order is not slot order."""
    with gzip.open(REF / "game-declarations.cs.txt.gz", "rt") as f:
        decl = re.search(
            r"^public class ItemSpawn : MonoBehaviour // TypeDefIndex: \d+\n\{\n(.*?)^\}",
            f.read(),
            re.MULTILINE | re.DOTALL,
        )[1]
    fields = {
        int(offset, 0): name
        for name, offset in re.findall(
            r"^\tpublic GameObject (\w+); // (0x[\dA-F]+)$", decl, re.MULTILINE
        )
    }
    (method,) = lookup("ItemSpawn.Update")
    if method["rva"] != "0x393960":
        raise ValueError("Unexpected ItemSpawn method")
    arms = re.findall(
        r"^  case (\w+):\n    lVar7 = \*\(longlong \*\)\(param_1 \+ (\w+)\);\n    break;",
        method["pseudocode"],
        re.MULTILINE,
    )
    result = {
        int(slot, 0): (int(offset, 0), fields[int(offset, 0)]) for slot, offset in arms
    }
    if (
        len(arms) != 55
        or set(result) != set(range(1, 56))
        or {o for o, _ in result.values()} != fields.keys()
    ):
        raise ValueError("Incomplete slot-to-field map")
    return result


def guid(meta):
    return re.search(r"^guid: ([0-9a-f]{32})$", meta.read_text(), re.MULTILINE)[1]


def read_prefab(asset):
    records = {}
    row = None
    with asset.open(encoding="utf-8-sig") as stream:
        for line in stream:
            h = HEADER.match(line)
            if h:
                row = {"class": int(h[1]), "links": {}}
                records[int(h[2])] = row
                continue
            if row is None:
                continue
            link = LINK.match(line)
            if link:
                key, file_id, external = link.groups()
                row["links"][key] = (int(file_id), external)
            elif line.startswith(("  m_Name: ", "  itemName: ", "  m_IsActive: ")):
                k, v = line.strip().split(":", 1)
                row[k] = v.strip()
    return records


def trace(project, scene_report):
    links = json.loads(scene_report.read_text())
    (inventory,) = [r for r in links["scripts"].values() if r["type"] == "Inventory"]
    ptr = inventory["fields"]["ItemsPrefab"]
    root_id = ptr["fileID"]
    assets = project / "Assets"
    (meta,) = [
        p for p in assets.rglob("*.prefab.meta") if guid(p) == ptr["external_guid"]
    ]
    asset = meta.with_suffix("")
    records = read_prefab(asset)
    script_types = {}
    for name in ("ItemSpawn", "ItemSeedData"):
        (script,) = assets.rglob(name + ".cs.meta")
        script_types[guid(script)] = name
    attached = defaultdict(list)
    for component in records.values():
        owner = component["links"].get("m_GameObject")
        script = component["links"].get("m_Script")
        if script:
            component["script"] = script_types.get(script[1])
        if owner and not owner[1]:
            attached[owner[0]].append(component)
    (spawn,) = [c for c in attached[root_id] if c.get("script") == "ItemSpawn"]
    raw = PORT.parent / "docs/pc-reference/gameplay/level1.json.gz"
    scene = json.loads(gzip.decompress(raw.read_bytes()))
    (inv_id,) = [
        k
        for k, v in scene["components"].items()
        if v[:3] == ["MonoBehaviour", inventory["owner"], "Inventory"]
    ]
    items = scene["fields"][inv_id]["ItemDefs"]
    if len(items) != 52 or len({x["itemInt"] for x in items}) != len(items):
        raise ValueError("Unexpected level1 ItemDefs")
    rows = []
    problems = []
    for slot, (offset, name) in sorted(slot_fields().items()):
        target, external = spawn["links"][name]
        row = {
            "slot": slot,
            "field": name,
            "field_offset": hex(offset),
            "fileID": target,
        }
        rows.append(row)
        child = records.get(target) if not external else None
        if not child or child["class"] != 1:
            problems.append(f"{name}: not a local GameObject")
            continue
        group = attached[target]
        row.update(
            child=child.get("m_Name"),
            initially_active=child.get("m_IsActive") == "1",
            rigidbodies=sum(c["class"] == 54 for c in group),
            seed_names=[
                c.get("itemName") for c in group if c.get("script") == "ItemSeedData"
            ],
        )
        if row["rigidbodies"] != 1:
            problems.append(f"{name}: expected one Rigidbody on this child")
        for item in items:
            if item["itemInt"] == slot:
                row["inventory"] = {
                    k: item[k]
                    for k in (
                        "itemName",
                        "textHighlighted",
                        "handObject",
                        "dropPoint",
                        "pickAudioClip",
                    )
                }
    return {
        "asset": str(asset.relative_to(project)),
        "sha256": hashlib.sha256(asset.read_bytes()).hexdigest(),
        "inventory_scene_component": inv_id,
        "prefab_reference": ptr,
        "raw_prefab_reference": scene["fields"][inv_id]["ItemsPrefab"],
        "slot_switch_rva": "0x393960",
        "rows": rows,
        "unresolved": problems,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("scene_report", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    report = trace(a.project, a.scene_report)
    a.out.write_text(json.dumps(report, indent=1) + "\n")
    print(
        f"::notice title=Original drop prefab::{len(report['rows'])} item slots inspected; {len(report['unresolved'])} unresolved child or Rigidbody references. Serialized data, not a Unity run."
    )
