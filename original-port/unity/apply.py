"""Apply the audited inventory and touch changes to a fresh v1.0.3 AssetRipper export.
This is a partial recovery, not an APK builder. Never replace different user scripts.
"""

import argparse
import re
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / "reference/project"
SRC = HERE / "source"
GAME_SCRIPTS = (
    "PickRay",
    "DoorRay",
    "Inventory",
    "MobileFPS",
    "PlayerViewSettings",
    "AnimatedStuff",
    "CrouchHolder",
    "ItemSpawn",
    "ItemSeedData",
)
ADAPTERS = ("LegacyGameplayTouch", "LegacyPlayerPad")


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Unrecognized exported script structure")
    return text.replace(old, new, 1)


def replace_methods(text, filename):
    # Each snippet contains complete original-signature methods, flush left at the
    # outer brace only. Refuse to replace non-stubs or an unmatched/extra fragment.
    src = (SRC / filename).read_text()
    block = re.compile(
        r"^((?:private|internal|public) [^\n]+\))\n\{\n.*?^\}", re.MULTILINE | re.DOTALL
    )
    last = 0
    for m in block.finditer(src):
        if src[last : m.start()].strip():
            raise ValueError("Unexpected fragment in " + filename)
        last = m.end()
        sig = m[1]
        stub = re.compile(
            r"^\t"
            + re.escape(sig)
            + r"\n\t\{\n(?:\t\t(?:return [^;]+;|(?:hit|isDoor) = default;)\n)*\t\}",
            re.MULTILINE,
        )
        fragment = textwrap.indent(m[0], "\t")
        replaced, n = stub.subn(lambda _, value=fragment: value, text)
        if n != 1:
            raise ValueError("Missing expected original stub: " + sig)
        text = replaced
    if not last or src[last:].strip():
        raise ValueError("Unmatched code in " + filename)
    return text


def patched(name):
    if name in ("Inventory", "MobileFPS", "PlayerViewSettings", "CrouchHolder"):
        return (SRC / (name + ".cs")).read_text()
    text = (REFERENCE / (name + ".cs.txt")).read_text()
    if name == "ItemSpawn":
        text = once(
            text,
            "public float DropForceItem;",
            "public float DropForceItem = 5f; // 0x394100",
        )
        return replace_methods(text, "ItemSpawn.update.cs.inc")
    if name == "ItemSeedData":
        text = once(text, "public int category;", "public int category = 3;")
        text = once(
            text,
            "public List<string> containedItems;",
            "public List<string> containedItems = new List<string>(); // 0x3921d0",
        )
        return replace_methods(text, "ItemSeedData.destroy.cs.inc")
    if name == "AnimatedStuff":
        # 0x2b7a60 compares ClosedName to these seven string literals. Leaving
        # IsPassageDoor at its exported false stub changes the busy/readiness gate.
        text = once(
            text,
            "internal bool IsPassageDoor => false;",
            'internal bool IsPassageDoor => ClosedName == "Innerdoor" || ClosedName == "KitchenDoor" || ClosedName == "SmallDoor" || ClosedName == "OldHouseWoodenDoor" || ClosedName == "MeatDoor" || ClosedName == "StealDoor" || ClosedName == "OuthouseDoor"; // 0x2b7a60',
        )
        text = once(
            text,
            "internal string InteractionName => null;",
            "internal string InteractionName => interactionName ?? (interactionName = gameObject.name); // 0x2b7990",
        )
        text = once(
            text,
            "internal bool IsInteractionBusy => false;",
            'internal bool IsInteractionBusy => InteractionName == "ProcessState" || (!IsPassageDoor && (IsPlayingDoorClip(OpenAnimation) || IsPlayingDoorClip(CloseAnimation))); // 0x2b7f90',
        )
        return replace_methods(text, "AnimatedStuff.interaction.cs.inc")
    if name == "DoorRay":
        text = replace_methods(text, "DoorRay.aim.cs.inc")
    if name == "PickRay":
        # Initializers lost by the exporter: PC PickRay::.ctor. Unity still
        # deserializes the original scene values over serialized public fields.
        for field, value in {
            "RaycastDis": "5f",
            "RaycastCheckItemDis": "1f",
            "CanDropDis": "true",
            "DropForceItem": "5f",
            "ImpactS1": "15f",
            "Gun1RayDistance": "25f",
            "ImpactS2": "25f",
            "Gun2RayDistance": "25f",
            "AmmoAmount": "1f",
            "SprayLeft": "6f",
            "lastPromptPixelLimit": "-1f",
            "nearbyHits": "new RaycastHit[16]",
            "aimFrame": "-1",
            "pickupParts": "new List<Renderer>(8)",
            "pickupHits": "new RaycastHit[48]",
        }.items():
            text = once(text, " " + field + ";\n", " " + field + " = " + value + ";\n")
        for part in ("aim", "prompts", "items"):
            text = replace_methods(text, f"PickRay.{part}.cs.inc")
        end = text.index("\n\tpublic GameObject Button;")
        start = text.index("\tinternal struct InteractionPress\n")
        text = text[:start] + (SRC / "InteractionPress.cs.inc").read_text() + text[end:]
        text = once(
            text,
            "\tprivate void HandleButtonClick1()\n\t{\n\t}",
            """\t// Original DropKey callback (PC 0x3d0880), not the pickup path.
\tprivate void HandleButtonClick1() { buttonClicked2 = true; }
\tinternal void MobileDropDown() { if (isActiveAndEnabled) HandleButtonClick1(); }""",
        )
        text = once(
            text,
            "\tprivate void ClearInteractionInput()\n\t{\n\t}",
            """\tprivate void ClearInteractionInput() // PC 0x3d0890
\t{
\t\tpress = default;
\t\tbuttonClicked = buttonClicked2 = false;
\t}""",
        )
    # Both ray types own the original InteractionPress value, not a shared global.
    return once(
        text,
        "\tprivate "
        + ("PickRay." if name == "DoorRay" else "")
        + "InteractionPress press;",
        "\tprivate "
        + ("PickRay." if name == "DoorRay" else "")
        + "InteractionPress press;\n\tinternal void MobilePrimaryDown() { if (isActiveAndEnabled) press.TouchDown(); }",
    )


def apply(project):
    if (project / "ProjectSettings/ProjectVersion.txt").read_text().splitlines()[
        0
    ].strip() != "m_EditorVersion: 2022.3.62f2":
        raise ValueError("Expected the pinned Unity version")
    if not (project / "Assets/1_Scenes/Scene.unity").is_file():
        raise ValueError("Missing original exported game scene")
    updates = {}
    for name in GAME_SCRIPTS:
        paths = list((project / "Assets").rglob(name + ".cs"))
        if len(paths) != 1:
            raise ValueError(f"Expected exactly one {name}.cs")
        path = paths[0]
        new = patched(name)
        current = path.read_text()
        if not path.with_suffix(".cs.meta").is_file():
            raise ValueError(f"Missing script GUID: {name}")
        if current not in [new, (REFERENCE / (name + ".cs.txt")).read_text()]:
            raise ValueError(f"Refusing to overwrite a changed {name}.cs")
        updates[path] = new
        if name == "PickRay":
            for name in ADAPTERS:
                hook = path.with_name(name + ".cs")
                adapter = (SRC / hook.name).read_text()
                if hook.exists() and hook.read_text() != adapter:
                    raise ValueError(f"Refusing to overwrite {hook}")
                updates[hook] = adapter
    # Validate the entire patch before touching the project. Leave all original .meta files intact.
    for path, content in updates.items():
        if not path.exists() or path.read_text() != content:
            path.write_text(content)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    apply(p.parse_args().project)
    print(
        "Applied recovered Inventory, first-person controller and touch input to the original scripts. Remaining stubs are not a playable game."
    )
