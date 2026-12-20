"""The real bytes are exercised by the packaged EXE on NTFS; these are fail-closed cases."""

import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path

from linker_inputs import repair
from support import linker_responses


def sha(data):
    return hashlib.sha256(data).hexdigest()


class RepairTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.plugins = self.project / "Assets/Plugins"
        self.plugins.mkdir(parents=True)
        self.inputs = {}
        self.pins = {}
        manifest = {}
        for name in ("Alpha.dll", "Beta.dll"):
            data = bytearray(512)
            data[:2] = b"MZ"
            struct.pack_into("<I", data, 0x3C, 128)
            data[128:132] = b"PE\0\0"
            struct.pack_into("<H", data, 150, 0x22)
            data[200 : 200 + len(name)] = name.encode()
            data = bytes(data)
            self.inputs[name] = data
            p = self.plugins / name
            p.write_bytes(data)
            p.with_suffix(".dll.meta").write_bytes(b"untouched meta")
            self.pins[name] = sha(data), sha(data[:151] + b"\x20" + data[152:])
            manifest["Assets/Plugins/" + name] = sha(data)
        (self.project / "PortPreparation.json").write_text(
            json.dumps({"retained_clr_dlls_requiring_editor_review": manifest})
        )

    def test_only_one_kind_bit_changed_and_second_run_leaves_files_alone(self):
        cache = self.project / "Library/Bee/existing"
        cache.parent.mkdir(parents=True)
        cache.write_bytes(b"import cache")
        other = self.plugins / "NotInPlan.dll"
        other.write_bytes(b"other DLL")
        result = repair(self.project, pins=self.pins)
        self.assertCountEqual(result["corrected"], self.pins)
        mtimes = {}
        for name, original in self.inputs.items():
            p = self.plugins / name
            fixed = p.read_bytes()
            self.assertEqual(
                [a ^ b for a, b in zip(original, fixed, strict=True) if a != b], [0x20]
            )
            self.assertEqual(struct.unpack_from("<H", fixed, 150)[0], 0x2022)
            self.assertEqual(p.with_suffix(".dll.meta").read_bytes(), b"untouched meta")
            mtimes[name] = p.stat().st_mtime_ns
        second = repair(self.project, pins=self.pins)
        self.assertCountEqual(second["alreadyLibrary"], self.pins)
        self.assertEqual(second["corrected"], [])
        self.assertEqual(
            mtimes, {n: (self.plugins / n).stat().st_mtime_ns for n in self.pins}
        )
        self.assertEqual(other.read_bytes(), b"other DLL")
        self.assertEqual(cache.read_bytes(), b"import cache")

    def test_refuses_modified_later_input_before_touching_earlier_input(self):
        (self.plugins / "Beta.dll").write_bytes(b"user content")
        with self.assertRaisesRegex(ValueError, "Unexpected bytes"):
            repair(self.project, pins=self.pins)
        self.assertEqual(
            (self.plugins / "Alpha.dll").read_bytes(), self.inputs["Alpha.dll"]
        )
        self.assertEqual((self.plugins / "Beta.dll").read_bytes(), b"user content")

    def test_refuses_missing_meta_bad_expected_output_or_open_editor(self):
        (self.project / "Temp").mkdir()
        lock = self.project / "Temp/UnityLockfile"
        lock.touch()
        with self.assertRaisesRegex(ValueError, "Close the Unity Editor"):
            repair(self.project, pins=self.pins)
        lock.unlink()
        orig, _ = self.pins["Beta.dll"]
        with self.assertRaisesRegex(ValueError, "Library hash mismatch"):
            repair(self.project, pins=dict(self.pins, **{"Beta.dll": (orig, "0" * 64)}))
        (self.plugins / "Beta.dll.meta").unlink()
        with self.assertRaisesRegex(ValueError, "Not the audited plug-in"):
            repair(self.project, pins=self.pins)
        self.assertEqual(
            (self.plugins / "Alpha.dll").read_bytes(), self.inputs["Alpha.dll"]
        )

    def test_only_direct_known_root_names_from_actual_invocation_enter_diagnostics(
        self,
    ):
        d = self.project / "Diagnostics"
        d.mkdir()
        rsp = self.project / "Library/Bee/artifacts/rsp"
        rsp.mkdir(parents=True)
        good = r'"C:\Example Tools\UnityLinker.exe" @Library\Bee\artifacts\rsp\1234.rsp'
        (d / "ci-player-errors.json").write_text(
            json.dumps(
                {
                    "errors": [
                        {"message": good + "\nUnityLinker.exe @../../unrelated.rsp"}
                    ]
                }
            )
        )
        (rsp / "1234.rsp").write_text(
            r"""--include-root-assembly="C:\Example Tools\BakeryRuntimeAssembly.dll"
"--include-unity-root-assembly=Library/Bee/artifacts/Android/Managed/Unity.TextMeshPro.dll"
--include-root-assembly=private-assembly-name.dll
--search-directory=/unrelated/GameJoltRuntime.dll
SENSITIVE PRIVATE VALUE""",
            encoding="utf-16",
        )
        (rsp / "42.rsp").write_text("--include-root-assembly=never-read.dll")
        evidence = linker_responses(self.project)
        self.assertEqual(
            evidence,
            [
                {
                    "response": "1234.rsp",
                    "read": True,
                    "explicitRootOptionsRead": 3,
                    "pinnedPluginsExplicitlyNamed": [
                        "BakeryRuntimeAssembly.dll",
                        "Unity.TextMeshPro.dll",
                    ],
                }
            ],
        )
        (rsp / "1234.rsp").unlink()
        self.assertEqual(
            linker_responses(self.project), [{"response": "1234.rsp", "read": False}]
        )
