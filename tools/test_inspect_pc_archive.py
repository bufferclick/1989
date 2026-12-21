import hashlib
import json
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import inspect_pc_archive as scanner


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.archive, self.report, self.dest = (
            root / "pc.zip",
            root / "inventory.json",
            root / "player",
        )
        pe = bytearray(70)
        pe[:2] = b"MZ"
        struct.pack_into("<I", pe, 60, 64)
        pe[64:] = b"PE\0\0\x64\x86"
        self.members = {
            "GameAssembly.dll": bytes(pe),
            scanner.release.PLUGIN: bytes(pe) + b"plugin fixture",
            scanner.release.METADATA: struct.pack("<II", 0xFAB11BAF, 29),
            "Granny Legacy_Data/level0": b"original serialized menu and click wiring",
            "Granny Legacy_Data/StreamingAssets/misc.bytes": b"not a recognized extension",
        }
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name, data in self.members.items():
                z.writestr(f"{scanner.release.ROOT}/{name}", data)
        self.pin = hashlib.sha256(self.archive.read_bytes()).hexdigest()

    def preserve_fixture(self):
        # Only the fixture has a synthetic pin; the CLI has no pin override.
        with patch.object(scanner.release, "ZIP_SHA", self.pin):
            return scanner.scan(self.archive, self.report, self.dest)

    def test_every_member_is_verbatim_without_extra_scripts(self):
        report = self.preserve_fixture()
        self.assertEqual(json.loads(self.report.read_text()), report)
        self.assertEqual(report["archive_sha256"], self.pin)
        self.assertEqual(set(report["verbatim_player"]), set(self.members))
        for name, original in self.members.items():
            row = report["verbatim_player"][name]
            self.assertEqual(
                (row["bytes"], row["sha256"]),
                (len(original), hashlib.sha256(original).hexdigest()),
            )
            self.assertEqual((self.dest / name).read_bytes(), original)
        self.assertEqual(
            report["verbatim_player"]["GameAssembly.dll"]["format"], "Windows PE x86-64"
        )
        self.assertEqual(report["groups"]["Source and build inputs"], [])
        self.assertEqual(
            hashlib.sha256(self.archive.read_bytes()).hexdigest(), self.pin
        )

    def test_inventories_an_unpinned_zip_but_will_not_stage_it(self):
        self.assertEqual(scanner.inventory(self.archive)["count"], len(self.members))
        with self.assertRaisesRegex(ValueError, "not the pinned"):
            scanner.scan(self.archive, self.report, self.dest)
        self.assertFalse(self.report.exists())
        self.assertFalse(self.dest.exists())

    def test_no_overwrites_or_report_in_original_tree(self):
        for collision in (self.archive, self.dest / "GameAssembly.dll"):
            with self.assertRaises(ValueError):
                scanner.scan(self.archive, collision, self.dest)
        self.assertFalse(self.dest.exists())
        self.dest.mkdir()
        sentinel = self.dest / "leave-me"
        sentinel.write_bytes(b"original")
        with self.assertRaises(FileExistsError):
            self.preserve_fixture()
        self.assertEqual(sentinel.read_bytes(), b"original")
        self.assertFalse(self.report.exists())

    def test_detects_changed_missing_or_extra_data_not_just_dlls(self):
        self.preserve_fixture()
        menu = self.dest / "Granny Legacy_Data/level0"
        menu.write_bytes(b"replacement UI")
        with self.assertRaisesRegex(ValueError, "differs"):
            scanner.verify_copy(self.archive, self.dest)
        menu.unlink()
        with self.assertRaisesRegex(ValueError, "Missing"):
            scanner.verify_copy(self.archive, self.dest)
        menu.write_bytes(self.members["Granny Legacy_Data/level0"])
        (self.dest / "Extra.cs").touch()
        with self.assertRaisesRegex(ValueError, "not in the ZIP"):
            scanner.verify_copy(self.archive, self.dest)


if __name__ == "__main__":
    unittest.main()
