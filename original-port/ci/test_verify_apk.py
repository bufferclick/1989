"""Package guard unit tests only; these tiny ZIP members are not a player."""

import json
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

from verify_apk import LIBRARIES, SCENES, check, check_badging


class ApkGuardTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.apk = Path(temp.name) / "fixture.zip"
        self.report = Path(temp.name) / "report.json"
        self.scene_data = {
            "editor": "2022.3.62f2",
            "issues": [],
            "resolvedDropChildren": 55,
            "scenes": [
                {"path": p, "gameObjects": 1, "missingBehaviours": 0} for p in SCENES
            ],
        }
        self.report.write_text(json.dumps(self.scene_data))
        self.members = dict.fromkeys(
            ["AndroidManifest.xml", "classes.dex", "assets/bin/Data/data.unity3d"], b"x"
        )
        for abi, machine in [("arm64-v8a", 183), ("x86_64", 62)]:
            elf = bytearray(64)
            elf[:6] = b"\x7fELF\x02\x01"
            struct.pack_into("<HH", elf, 16, 3, machine)
            for lib in LIBRARIES:
                self.members[f"lib/{abi}/{lib}"] = elf

    def make_zip(self):
        with zipfile.ZipFile(self.apk, "w") as z:
            for name, data in self.members.items():
                z.writestr(name, data)

    def test_packaged_version_code(self):
        base = "package: name='org.grannylegacy.portdiagnostic' versionCode='{}' versionName='diagnostic'\r\nsdkVersion:'24'\r\napplication-debuggable"
        self.assertEqual(check_badging(base.format(47)), 47)
        for value in ("0", "-1", "", "1.2", "2147483648"):
            with (
                self.subTest(value=value),
                self.assertRaisesRegex(ValueError, "versionCode"),
            ):
                check_badging(base.format(value) + "\nother: versionCode='1'")

    def test_expected_members(self):
        self.make_zip()
        check(self.apk, self.report)

    def test_missing_plugin_and_wrong_architecture(self):
        key = "lib/arm64-v8a/libgranny_seed_graph.so"
        del self.members[key]
        self.make_zip()
        with self.assertRaises(KeyError):
            check(self.apk, self.report)
        self.members[key] = self.members["lib/x86_64/libgranny_seed_graph.so"]
        self.make_zip()
        with self.assertRaisesRegex(ValueError, "Wrong Android ELF"):
            check(self.apk, self.report)

    def test_missing_scene_and_non_unity_zip(self):
        self.scene_data["scenes"].pop()
        self.make_zip()
        self.report.write_text(json.dumps(self.scene_data))
        with self.assertRaisesRegex(ValueError, "Editor import"):
            check(self.apk, self.report)
        self.scene_data["scenes"].append(
            {"path": SCENES[-1], "gameObjects": 1, "missingBehaviours": 0}
        )
        self.report.write_text(json.dumps(self.scene_data))
        del self.members["assets/bin/Data/data.unity3d"]
        self.make_zip()
        with self.assertRaisesRegex(ValueError, "Unity player"):
            check(self.apk, self.report)
