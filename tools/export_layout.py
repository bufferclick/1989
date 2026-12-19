"""Bake Unity RectTransforms into a resolution-independent 1920 x 1080 touch scene.

The runtime receives plain geometry, text, colors and sprite names, not Unity objects
or PC scripts. Called by import_pc.py for the pinned v1.0.3 scene format.
"""

import base64
import json
import math
import struct


def layout(level, resources):
    nodes = {int(k): v for k, v in level["nodes"].items()}
    externals = level["externals"]

    def asset(b, off):
        fid, pid = struct.unpack_from("<iq", b, off)
        if not 0 < fid < len(externals):
            return ""
        return resources.get(externals[fid], {}).get(str(pid), ["", ""])[1] or ""

    def color(b, off):
        return "#" + "".join(
            f"{max(0, min(255, round(v * 255))):02x}"
            for v in struct.unpack_from("<4f", b, off)
        )

    def visit(i, parent, frame, rows):
        src = nodes[i]
        name = src["n"]
        if (
            "r" not in src
            or name.strip() in ("DISABLED", "DIS", "PlayB_OLD")
            or "Scrapped" in name
        ):
            return
        X, Y, W, H, SX, SY = frame
        ax, ay, bx, by, dx, dy, w, h, px, py = src["r"]
        w += (bx - ax) * W
        h += (by - ay) * H
        x = X + SX * ((ax + (bx - ax) * px) * W + dx)
        y = Y + SY * ((ay + (by - ay) * py) * H + dy)
        sx, sy = src["s"]
        sx *= SX
        sy *= SY
        left = x - px * w * sx
        bottom = y - py * h * sy
        right = left + w * sx
        top = bottom + h * sy
        row = {
            "name": name,
            "parent": parent,
            "rect": [
                round(v, 2)
                for v in (
                    min(left, right),
                    1080 - max(top, bottom),
                    abs(w * sx),
                    abs(h * sy),
                )
            ],
        }
        if not src["on"]:
            row["off"] = True
        if sx < 0:
            row["flip"] = True
        if sy < 0:
            row["flipY"] = True
        if abs(src["z"]) > 0.001:
            row["angle"] = round(-math.degrees(2 * math.asin(src["z"])), 2)
        for typ, raw in src.get("m", []):
            b = base64.b64decode(raw)
            if typ == "Image":
                row["sprite"] = asset(b, 56)
                c = color(b, 12)
                if c != "#ffffffff":
                    row["tint"] = c
            elif typ == "TextMeshProUGUI":
                (size,) = struct.unpack_from("<I", b, 56)
                end = (60 + size + 3) & ~3
                text = b[60 : 60 + size].decode()
                row["text"] = text
                font = asset(b, end + 4)
                mat = asset(b, end + 16)
                font_size = struct.unpack_from("<f", b, end + 192)[0]
                style, ha, va = struct.unpack_from("<3i", b, end + 216)
                row["size"] = round(font_size * abs(sy), 2)
                if "Oswald" in font:
                    row["font"] = "Oswald"
                if style & 1 or "Bold" in mat:
                    row["bold"] = True
                if style & 4:
                    row["underline"] = True
                if ha != 2:
                    row["align"] = "right" if ha == 4 else "left"
                if va != 512:
                    row["vertical"] = "start" if va == 256 else "end"
                c = color(b, end + 52)
                if c != "#ffffffff":
                    row["ink"] = c
            elif typ in ("Button", "Toggle", "Slider"):
                row["control"] = typ.lower()
                if typ == "Slider":
                    row["range"] = [
                        round(v, 3) for v in struct.unpack_from("<ff", b, 304)
                    ]
        idx = len(rows)
        rows.append(row)
        for c in src["c"]:
            visit(c, idx, (left, bottom, w, h, sx, sy), rows)

    root = next(n for n in nodes.values() if n["n"] == "UI" and not n["p"])
    panels = {}
    for ch in root["c"]:
        name = nodes[ch]["n"]
        if name not in (
            "FirstPart",
            "SecondPart",
            "PartVisuals",
            "LoadItUpPart",
            "Shop",
            "ProMenu",
            "KeyMenu",
        ):
            continue
        panels[name] = []
        visit(ch, -1, (0, 0, 1920, 1080, 1, 1), panels[name])
    return panels


def write(panels, target):
    target.write_text(
        "{\n"
        + ",\n".join(
            json.dumps(key)
            + ": [\n"
            + ",\n".join(
                json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows
            )
            + "\n]"
            for key, rows in panels.items()
        )
        + "\n}\n",
        encoding="utf-8",
    )
