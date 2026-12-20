"""Patch actual exported script text, then compile/run the input and Inventory bodies.
The fixture substitutes engine objects and supplies the hit; it is not a game/device test.
"""

import gzip
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS.parent))
from apply import GAME_SCRIPTS, REFERENCE, apply

sys.path.insert(0, str(TESTS.parents[1] / "native"))
from emit import emit
from pickray import emit as emit_rays

sys.path.insert(0, str(TESTS.parents[1] / "leaves"))
from bindings import link


def run(tmp):
    project = tmp / "ExportedProject"
    scripts = project / "Assets/Scripts/Assembly-CSharp"
    scripts.mkdir(parents=True)
    for n in GAME_SCRIPTS:
        p = scripts / (n + ".cs")
        shutil.copyfile(REFERENCE / (n + ".cs.txt"), p)
        p.with_suffix(".cs.meta").write_text("test-guid-" + n)
    (project / "Assets/1_Scenes").mkdir()
    (project / "Assets/1_Scenes/Scene.unity").touch()
    (project / "ProjectSettings").mkdir()
    (project / "ProjectSettings/ProjectVersion.txt").write_text(
        "m_EditorVersion: 2022.3.62f2\n"
    )
    apply(project)
    apply(project)
    text = (scripts / "PickRay.cs").read_text()
    start = text.index("\tinternal struct InteractionPress\n")
    end = text.index("\n\tpublic GameObject Button;", start)
    host = tmp / "host"
    host.mkdir()
    (host / "PickRay.cs").write_text(
        "using UnityEngine;\npublic class PickRay {\n" + text[start:end] + "}\n"
    )
    for f in ["Inventory.cs", "LegacyGameplayTouch.cs"]:
        shutil.copyfile(scripts / f, host / f)
    for f in ["EngineDoubles.cs", "Contract.cs"]:
        shutil.copyfile(TESTS / f, host / f)
    for n in GAME_SCRIPTS:
        assert (scripts / (n + ".cs.meta")).read_text() == "test-guid-" + n
    (host / "Contract.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup></Project>'
    )
    subprocess.run(
        ["dotnet", "build", "-c", "Release", "--nologo"], cwd=host, check=True
    )
    emit(tmp / "native")
    lib = host / "bin/Release/net8.0/libgranny_seed_graph.so"
    subprocess.run(
        [
            "cc",
            "-std=c11",
            "-O2",
            "-fPIC",
            "-shared",
            "-fvisibility=hidden",
            str(tmp / "native/original-decisions.c"),
            "-o",
            str(lib),
        ],
        check=True,
    )
    subprocess.run(["dotnet", str(lib.parent / "Contract.dll")], check=True)

    motion = tmp / "motion"
    motion.mkdir()
    for name in (
        "LegacyPlayerPad.cs",
        "MobileFPS.cs",
        "PlayerViewSettings.cs",
        "CrouchHolder.cs",
    ):
        shutil.copyfile(scripts / name, motion / name)
    for name in ("MotionContract.cs", "MotionEngine.cs"):
        shutil.copyfile(TESTS / name, motion / name)
    (motion / "Motion.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><DefineConstants>UNITY_ANDROID</DefineConstants></PropertyGroup></Project>'
    )
    subprocess.run(["dotnet", "run", "-c", "Release"], cwd=motion, check=True)

    ray = tmp / "ray"
    ray.mkdir()
    for name in ("RayEngine.cs", "EngineDoubles.cs", "RayContract.cs"):
        shutil.copyfile(TESTS / name, ray / name)
    native_ref = REFERENCE.parent / "native"
    bindings = json.loads(
        gzip.decompress((native_ref / "seed-interop.json.gz").read_bytes())
    )["methods"]
    for name in (
        "PickRay",
        "DoorRay",
        "AnimatedStuff",
        "LegacyGameplayTouch",
        "Inventory",
    ):
        text = (scripts / (name + ".cs")).read_text()
        if name in ("PickRay", "DoorRay"):
            for row in bindings:
                if row["class"] == name:
                    text = link(text, row["managed"], name, row["entry_point"])
                    if text is None:
                        raise ValueError(f"Missing original import: {row['managed']}")
        (ray / (name + ".cs")).write_text(text)
    (ray / "Ray.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><AllowUnsafeBlocks>true</AllowUnsafeBlocks><DefineConstants>UNITY_ANDROID</DefineConstants></PropertyGroup></Project>'
    )
    subprocess.run(
        ["dotnet", "build", "--nologo", "-c", "Release"], cwd=ray, check=True
    )
    emit_rays(json.loads((native_ref / "pick-tables.json").read_text()), tmp / "native")
    dest = ray / "bin/Release/net8.0/libgranny_seed_graph.so"
    subprocess.run(
        [
            "cc",
            "-std=c11",
            "-O2",
            "-shared",
            "-fPIC",
            "-fvisibility=hidden",
            tmp / "native/original-decisions.c",
            "-o",
            dest,
        ],
        check=True,
    )
    subprocess.run(["dotnet", dest.parent / "Ray.dll"], check=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
