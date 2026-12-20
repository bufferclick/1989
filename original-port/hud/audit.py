"""Verify original target graphics, including text-only buttons, without UnityPy."""

import argparse
import hashlib
import json
import struct
from pathlib import Path


def audit(root, all_images=False):
    hud = json.loads((root / "hud.json").read_text())
    sprites = hud["sprites"]
    nodes = hud["nodes"]
    out = [
        "# Gameplay controls from v1.0.3",
        "",
        "These are the graphics assigned in the shipped house scene, before tint, scaling or localization. Images below are direct sprite exports. A text button is not a missing sprite. This is a reference, not a replacement UI.",
        "",
        "| Original button | Target graphic |",
        "|---|---|",
    ]
    if hud["errors"]:
        raise ValueError(f"{len(hud['errors'])} unresolved HUD components")
    for name, s in sprites.items():
        if not s["gameplay"] and not all_images:
            continue
        png = (root / "sprites" / name).read_bytes()
        if (
            hashlib.sha256(png).hexdigest() != s["sha256"]
            or png[:8] != b"\x89PNG\r\n\x1a\n"
            or list(struct.unpack_from(">II", png, 16)) != s["pixels"]
        ):
            raise ValueError(f"Mismatched original sprite: {name}")
    graphic_count = text_count = 0
    for b in sorted(
        (b for b in hud["bindings"] if b["gameplay"]), key=lambda b: b["path"]
    ):
        node = nodes[str(b["go"])]
        (button,) = [c for c in node["components"] if c["class"] == "Button"]
        target = button["targetGraphic"]
        graphic_node = nodes[str(target["gameObject"])]
        (graphic,) = [c for c in graphic_node["components"] if c["id"] == target["id"]]
        if not (graphic_node["path"] + "/").startswith(node["path"] + "/"):
            raise ValueError("Target graphic not on button or its child")
        if graphic["class"] == "Image":
            src = graphic["png"]
            s = sprites[Path(src).name]
            assert s["gameplay"]
            label = f'<img src="{src}" width="42" alt="{s["name"]}"> `{s["name"]}`'
            graphic_count += 1
        elif graphic["class"] == "TextMeshProUGUI" and graphic["m_text"]:
            label = f"TextMeshPro: `{graphic['m_text']}`"
            text_count += 1
        else:
            raise ValueError(f"No shipped visual for {b['path']}")
        out.append(
            f"| `{node['path'].removeprefix('UI_Elements/')}` ({b['go']}) | {label} |"
        )
    if graphic_count + text_count != 23:
        raise ValueError("Incomplete v1.0.3 gameplay button bindings")
    out.extend(
        [
            "",
            "## All gameplay sprites",
            "",
            "| Sprite | Original pixels | File and path ID |",
            "|---|---:|---|",
        ]
    )
    for name, s in sorted(sprites.items(), key=lambda p: p[1]["name"]):
        if s["gameplay"]:
            out.append(
                f"| [{s['name']}](sprites/{name}) | {s['pixels'][0]} × {s['pixels'][1]} | `{s['file']}` / {s['id']} |"
            )
    out.extend(
        [
            "",
            "The joystick knob/ring, highlights, crosshair, ammo and progress bars are included even when they are not the target of a Button. Original RectTransforms, labels/fonts, parent visibility and tints are in `hud.json`. Non-gameplay settings sprites are in the full UI artifact, not duplicated in Git.",
            "",
            f"{graphic_count} image buttons and {text_count} text buttons. Original `Mobile_Port` is disabled in the Windows scene; all 23 gameplay buttons have zero persistent onClick calls. Neither fact proves that gameplay executes on a phone.",
            "",
        ]
    )
    return "\n".join(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--all-images", action="store_true")
    a = p.parse_args()
    (a.root / "Controls.md").write_text(audit(a.root, a.all_images))
