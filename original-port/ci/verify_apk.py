"""Reject non-Unity, wrong-ABI or incomplete build artifacts before APK upload.
The Android SDK separately verifies the package ID and APK signature. Neither
of these package checks is a gameplay or device test.
"""

import argparse
import json
import re
import struct
import zipfile
from pathlib import Path

SCENES = [f"Assets/1_Scenes/{name}.unity" for name in ("Menu", "Scene", "EndScene")]
LIBRARIES = ("libil2cpp.so", "libunity.so", "libgranny_seed_graph.so")


def check_badging(text):
    """Read Android's *packaged* version from the package row of aapt dump badging."""
    lines = text.splitlines()
    packages = [s for s in lines if s.startswith("package: ")]
    code = (
        re.match(
            r"package: name='org\.grannylegacy\.portdiagnostic' versionCode='([0-9]{1,10})'(?= |$)",
            packages[0],
        )
        if len(packages) == 1
        else None
    )
    if (
        not code
        or not 1 <= int(code[1]) <= 2**31 - 1
        or "sdkVersion:'24'" not in lines
        or "application-debuggable" not in lines
    ):
        raise ValueError(
            "Expected diagnostic package ID, a positive Android versionCode, minimum SDK 24 and a debuggable APK."
        )
    return int(code[1])


def check(apk, report):
    scene_check = json.loads(report.read_bytes())
    scenes = scene_check["scenes"]
    if (
        scene_check["editor"] != "2022.3.62f2"
        or scene_check["issues"]
        or scene_check["resolvedDropChildren"] != 55
        or [row["path"] for row in scenes] != SCENES
        or any(row["missingBehaviours"] or row["gameObjects"] <= 0 for row in scenes)
    ):
        raise ValueError("The original project's Editor import did not pass")
    with zipfile.ZipFile(apk) as contents:
        names = set(contents.namelist())
        if not {"AndroidManifest.xml", "classes.dex"}.issubset(names) or not any(
            name.startswith("assets/bin/Data/") and not name.endswith("/")
            for name in names
        ):
            raise ValueError("Expected an Android Unity player with scene data")
        for abi, machine in [("arm64-v8a", 183), ("x86_64", 62)]:
            for lib in LIBRARIES:
                member = f"lib/{abi}/{lib}"
                with contents.open(member) as stream:
                    header = stream.read(64)
                if (
                    len(header) != 64
                    or header[:6] != b"\x7fELF\x02\x01"
                    or struct.unpack_from("<HH", header, 16) != (3, machine)
                ):
                    raise ValueError(f"Wrong Android ELF in {member}")
    print(
        "Editor report passed; APK contains the IL2CPP player and recovered plug-in for both ABIs."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("apk", type=Path)
    p.add_argument("report", type=Path)
    p.add_argument(
        "--badging",
        type=Path,
        help="Output of Android SDK aapt dump badging for this same APK",
    )
    a = p.parse_args()
    if a.badging:
        print(
            "Verified packaged Android versionCode:",
            check_badging(a.badging.read_text(encoding="utf-8")),
        )
    check(a.apk, a.report)
