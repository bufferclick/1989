"""Patch actual exported script text, then compile/run the input and Inventory bodies.
The fixture substitutes engine objects and supplies the hit; it is not a game/device test.
"""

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
    for name in ("LegacyPlayerPad.cs", "MobileFPS.cs", "PlayerViewSettings.cs"):
        shutil.copyfile(scripts / name, motion / name)
    for name in ("MotionContract.cs", "MotionEngine.cs"):
        shutil.copyfile(TESTS / name, motion / name)
    (motion / "Motion.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><DefineConstants>UNITY_ANDROID</DefineConstants></PropertyGroup></Project>'
    )
    subprocess.run(["dotnet", "run", "-c", "Release"], cwd=motion, check=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
