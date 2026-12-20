"""Upgrade the pinned Unity project in place, *before* opening the Editor.

Rebind only the 29 audited DLL-local MonoScript IDs to the corresponding official
package MonoScripts. Serialized GameObjects, sprites, events, component IDs and
unrelated bytes stay in place. Keep old DLLs/metas outside the AssetDatabase;
Unity sees exactly one copy of each assembly. Never patch Library or the ZIP.
"""

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from editor_lock import marker_present
from linker_inputs import PINS

PAYLOAD = Path(__file__).resolve().parent / "startup"
STUBS = {
    "Unity.AI.Navigation.dll": "2fa277733cf6e1533c5b7283121f7261",
    "UnityEngine.UI.dll": "d3e719b59ab71ba3f6b398058c866280",
    "Unity.TextMeshPro.dll": "67dfb1fdfb2b407222eda8e23ac8b724",
}
RETAINED = {name: pin for name, pin in PINS.items() if name not in STUBS}
PACKAGES = {
    "com.unity.ai.navigation": "1.1.7",
    "com.unity.ugui": "1.0.0",
    "com.unity.textmeshpro": "3.0.9",
}
ICON_SHA = "874ac9f2c0ffd2009298fcdc92c4d9f10f6c0785347cf62dc730ccce9c73d5f0"
GAME = "Assets/Scripts/Assembly-CSharp/"
HOOKS = {
    GAME + "MainMenu.cs": (
        "cef1628ee5f132a68cbea1ef253879bd9b0c684725a49b9e00130211dfad2c9c",
        {
            "private void Start()": "BuffersAndroidStartup.ShowMenu(this);",
            "public void PlayLoad()": "if (loadingGame == null) loadingGame = BuffersAndroidStartup.LoadHouse();",
        },
    ),
    GAME + "Days.cs": (
        "44f594659c54e3640095947f16e332fedc54fe077361592f21f22e1f13900578",
        {"private void Start()": "BuffersAndroidStartup.EnterHouse(this);"},
    ),
}
# The 1.1.0 EXE also used this folder. Accept only its exact prior script (or
# CRLF checkout) when upgrading; never overwrite an unknown local edit.
PRIOR_FILES = {
    "Assets/BuffersAndroid/BuffersAndroidStartup.cs": "f271dcfaa24383eae07e07c1190eca5ab8b507c7c58ff810aa8e4e29e68a48e2"
}
BUILD = "Assets/Editor/BuffersPcBuild.cs"
BUILD_SHA = "f1308a0a463c2356d161a1b1217ccae38ec0d46eb6f8a8ffec1818639a14e65f"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rebind(data, scripts):
    for guid, types in scripts.items():
        g = guid.encode()
        if g not in data:
            continue

        def sub(m, types=types):
            entry = types.get(m[1].decode())
            if not entry:
                raise ValueError("Unknown serialized UI type ID: " + m[1].decode())
            return b"{fileID: 11500000, guid: " + entry[1].encode() + b", type: 3}"

        data = re.sub(rb"\{fileID: (-?\d+), guid: " + g + rb", type: 3\}", sub, data)
        if g in data:
            raise ValueError("Unrecognized reference to the original UI plug-in")
    return data


def hooks(data, digest, replacements):
    """Accept the audited before/after source, including BOM/Windows newlines."""
    text = data.decode("utf-8-sig").replace("\r\n", "\n")
    before = text
    for old, new in replacements:
        if before.count(new) == 1:
            before = before.replace(new, old)
    if sha(before.encode()) != digest:
        raise ValueError(
            "Startup source differs from the prepared project. Local edits kept."
        )
    after = before
    for old, new in replacements:
        if after.count(old) != 1:
            raise ValueError("Missing expected startup hook")
        after = after.replace(old, new)
    if text == after:
        return data
    return (b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b"") + (
        after.replace("\n", "\r\n") if b"\r\n" in data else after
    ).encode()


def dependencies(data):
    value = json.loads(data)
    deps = value["dependencies"]
    for name, version in PACKAGES.items():
        if deps.get(name, version) != version:
            raise ValueError("Custom Unity package version: " + name)
    if all(n in deps for n in PACKAGES):
        return data
    deps.update(PACKAGES)
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


class Plan:
    """Stage changes on this volume. Validate all inputs before any project writes."""

    def __init__(self, project, stage):
        self.project = project
        self.stage = stage
        self.changes = []

    def path(self, rel):
        p = self.project / rel
        if not p.is_relative_to(self.project) or p.resolve() != p:
            raise ValueError("Refusing a linked project input: " + rel)
        return p

    def read(self, rel):
        p = self.path(rel)
        if not p.exists():
            return None
        if not p.is_file() or p.stat().st_size > 160 * 1024**2:
            raise ValueError("Unexpected project input: " + rel)
        return p.read_bytes()

    def change(self, rel, old, new):
        if old == new:
            return
        staged = self.stage / str(len(self.changes)) if new is not None else None
        if staged:
            staged.write_bytes(new)
        self.changes.append((rel, sha(old) if old is not None else None, staged))

    def install(self, rel, data):
        old = self.read(rel)
        if (
            old is not None
            and old != data
            and (
                rel not in PRIOR_FILES
                or sha(old.replace(b"\r\n", b"\n")) != PRIOR_FILES[rel]
            )
        ):
            raise ValueError("Conflicting local startup file: " + rel)
        self.change(rel, old, data)

    def apply(self, check):
        for rel, expected, staged in self.changes:
            check()
            if marker_present(self.project):
                raise ValueError(
                    "Unity opened the project during startup repair. Close it and retry here."
                )
            p = self.path(rel)
            current = self.read(rel)
            if (sha(current) if current is not None else None) != expected:
                raise ValueError("Project changed during startup repair: " + rel)
            if staged:
                p.parent.mkdir(parents=True, exist_ok=True)
                os.replace(staged, p)
            else:
                # Disabled reference-only plug-in already saved outside Assets (see below).
                p.unlink()


def retire_stubs(plan, manifest):
    for name, guid in STUBS.items():
        prefix = "Assets/Plugins/" + name
        if manifest.get(prefix) != PINS[name][0]:
            raise ValueError("Not the audited preparation manifest: " + name)
        for suffix in ("", ".meta"):
            rel = prefix + suffix
            parked = "BuffersReferenceOnly/" + name + suffix
            current, backup = plan.read(rel), plan.read(parked)
            data = backup if current is None else current
            if (
                data is None
                or (suffix == "" and sha(data) not in PINS[name])
                or (
                    suffix
                    and (
                        b"guid: " + guid.encode() not in data.splitlines()
                        or b"PluginImporter:" not in data.splitlines()
                    )
                )
            ):
                raise ValueError("Unknown or missing reference-only UI input: " + rel)
            plan.install(parked, data)
            plan.change(rel, current, None)


def repair(project, check=lambda: None):
    project = project.resolve()
    if marker_present(project) or not (project / "PortPreparation.json").is_file():
        raise ValueError("Close Unity and use the prepared project; keep Library/Bee.")
    with tempfile.TemporaryDirectory(dir=project, prefix="buffers-startup-") as td:
        plan = Plan(project, Path(td))
        if (
            b"m_EditorVersion: 2022.3.62f2"
            not in plan.read("ProjectSettings/ProjectVersion.txt")
            .removeprefix(b"\xef\xbb\xbf")
            .splitlines()
        ):
            raise ValueError("Unexpected Unity version")
        scripts = json.loads((PAYLOAD / "ui-scripts.json").read_bytes())
        assets = json.loads((PAYLOAD / "ui-assets.json").read_bytes())
        replaced = 0
        for rel in assets:
            check()
            old = plan.read(rel)
            if not old or b"%YAML" not in old[:10]:
                raise ValueError("Missing serialized original UI asset: " + rel)
            new = rebind(old, scripts)
            replaced += new != old
            plan.change(rel, old, new)
        rel = "Packages/manifest.json"
        old = plan.read(rel)
        plan.change(rel, old, dependencies(old))
        for rel, (pin, methods) in HOOKS.items():
            replacements = [
                (
                    sig + "\n\t{\n\t}",
                    sig + "\n\t{\n#if UNITY_ANDROID\n\t\t" + code + "\n#endif\n\t}",
                )
                for sig, code in methods.items()
            ]
            old = plan.read(rel)
            plan.change(rel, old, hooks(old, pin, replacements))
        old = plan.read(BUILD)
        anchor = "            OriginalPortCIBuild.Run();"
        plan.change(
            BUILD,
            old,
            hooks(
                old,
                BUILD_SHA,
                [
                    (
                        anchor,
                        "            BuffersAndroidPresentation.Configure();\n"
                        + anchor,
                    )
                ],
            ),
        )
        icon = (
            PAYLOAD / "ic_launcher.png"
        )  # bundled from the game's existing launcher artwork
        if not icon.is_file():
            icon = (
                PAYLOAD.parents[1] / "app/src/main/res/mipmap-xxxhdpi/ic_launcher.png"
            )
        art = icon.read_bytes()
        if sha(art) != ICON_SHA:
            raise ValueError("Bundled Granny launcher artwork differs from its pin")
        plan.install("Assets/BuffersAndroid/GrannyIcon.png", art)
        for f in (
            "GrannyBackground.png",
            "GrannyForeground.png",
            "BuffersAndroidStartup.cs",
            "BuffersAndroidPresentation.cs",
        ):
            folder = (
                "Assets/Editor/" if "Presentation" in f else "Assets/BuffersAndroid/"
            )
            plan.install(folder + f, (PAYLOAD / f).read_bytes())
        retire_stubs(
            plan,
            json.loads(plan.read("PortPreparation.json"))[
                "retained_clr_dlls_requiring_editor_review"
            ],
        )
        plan.apply(check)
        return {
            "changedFiles": len(plan.changes),
            "reboundAssets": replaced,
            "verifiedAssets": len(assets),
        }
