import hashlib
import json
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

import prepare


class PreparationTest(unittest.TestCase):
    def test_pe_classification(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dependency.dll"
            for magic, start in ((0x10B, 96), (0x20B, 112)):
                data = bytearray(64 + 24 + start + 16 * 8)
                data[:2] = b"MZ"
                struct.pack_into("<I", data, 60, 64)
                data[64:68] = b"PE\0\0"
                struct.pack_into("<H", data, 84, len(data) - 88)
                struct.pack_into("<H", data, 88, magic)
                struct.pack_into("<I", data, 88 + start - 4, 16)
                path.write_bytes(data)
                self.assertFalse(prepare.managed_pe(path))
                struct.pack_into("<II", data, 88 + start + 14 * 8, 8192, 72)
                path.write_bytes(data)
                self.assertTrue(prepare.managed_pe(path))
            path.write_bytes(b"not a DLL")
            with self.assertRaises(ValueError):
                prepare.managed_pe(path)

    def test_all_members_and_cpu_runs_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hashes = {}
            name = "sample"
            (root / "methods.json").write_text(json.dumps({name: {}}))
            bindings = {
                "binary_sha256": prepare.GAME_ASSEMBLY,
                "methods": [
                    {"class": "ItemSpawn", "entry_point": name},
                    {"class": "Other", "entry_point": "still_missing"},
                ],
            }
            with zipfile.ZipFile(root / prepare.AAR, "w") as z:
                for abi, (cpu, machine) in prepare.ABIS.items():
                    elf = bytearray(64)
                    elf[:6] = b"\x7fELF\x02\x01"
                    struct.pack_into("<HH", elf, 16, 3, machine)
                    key = f"jni/{abi}/libgranny_seed_graph.so"
                    z.writestr(key, elf)
                    hashes[key] = hashlib.sha256(elf).hexdigest()
                    (root / abi).mkdir()
                    (root / abi / "exports.txt").write_text(name + "\n")
                    (root / abi / "libgranny_seed_graph.so").write_bytes(elf)
                    (root / cpu).write_text(
                        "ORIGINAL_DECISIONS_MATCH=2\nORIGINAL_PICKRAY_MATCH=3\nORIGINAL_ITEMSPAWN_MATCH=4\n"
                    )
                z.writestr("AndroidManifest.xml", "<manifest/>")
            (root / "aar-manifest.json").write_text(
                json.dumps(
                    {
                        "sha256": prepare.digest(root / prepare.AAR),
                        "files": hashes,
                        "exports": 1,
                    }
                )
            )
            self.assertEqual(
                prepare.native_inputs(root, bindings)[
                    "verified_managed_imports_without_android_body"
                ],
                ["still_missing"],
            )
            (root / "x86_64-cpu.txt").write_text("ORIGINAL_DECISIONS_MATCH=2\n")
            with self.assertRaisesRegex(ValueError, "missing CPU comparison"):
                prepare.native_inputs(root, bindings)
            (root / "arm64-v8a/libgranny_seed_graph.so").write_bytes(bytes(64))
            with self.assertRaisesRegex(ValueError, "wrong library"):
                prepare.native_inputs(root, bindings)
