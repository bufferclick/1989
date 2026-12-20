"""Read original Unity text scene records and report authored ray/component/graphic links.
Don't load or modify the project and don't identify objects by guessed game names.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path

HEADER = re.compile(r"^--- !u!(\d+) &(-?\d+)")
LINK = re.compile(r"^  (\w+): \{fileID: (-?\d+)(?:, guid: ([a-f0-9]+), type: \d+)?\}$")
CLASSES = ("PickRay", "DoorRay", "MobileFPS", "Inventory", "CrouchHolder")


def trace(project):
    types = {}
    for name in CLASSES:
        (meta,) = (project / "Assets").rglob(name + ".cs.meta")
        guid = re.search(r"^guid: ([a-f0-9]+)$", meta.read_text(), re.MULTILINE)[1]
        types[guid] = name
    scene = project / "Assets/1_Scenes/Scene.unity"
    records = {}
    scripts = {}
    row = None
    with scene.open(encoding="utf-8") as f:
        for line in f:
            h = HEADER.match(line)
            if h:
                row = {"classID": int(h[1])}
                file_id = int(h[2])
                records[file_id] = row
                script = None
                continue
            if row is None:
                continue
            if line.startswith("  m_Name: "):
                row["name"] = line.strip("\r\n")[10:]
            m = LINK.match(line)
            if not m:
                continue
            field, target, guid = m.groups()
            target = int(target)
            if field == "m_GameObject":
                row["owner"] = target
            elif field == "m_Script" and guid in types:
                script = {"type": types[guid], "owner": row["owner"], "fields": {}}
                scripts[file_id] = script
            elif script is not None and not field.startswith("m_"):
                script["fields"][field] = (target, guid)
    for s in scripts.values():
        s["owner_name"] = records[s["owner"]]["name"]
        for k, (target, guid) in s["fields"].copy().items():
            dest = {"fileID": target}
            if guid:
                dest["external_guid"] = guid
            elif target:
                row = records[target]
                dest["classID"] = row["classID"]
                dest["gameObject"] = records[row.get("owner", target)].get("name")
            s["fields"][k] = dest
    if {s["type"] for s in scripts.values()} != set(CLASSES):
        raise ValueError("Expected original scene component links")
    with scene.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return {"scene_sha256": digest, "scripts": scripts}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    a.out.write_text(json.dumps(trace(a.project), indent=1) + "\n")
