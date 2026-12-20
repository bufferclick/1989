"""Warm 1.0.1 -> 1.0.2 input migration, also exercised on the real ZIP in Windows CI."""

import tempfile
import unittest
from pathlib import Path

from android_settings import CURSOR, CURSOR_GUID, CURSOR_REF, SETTINGS, repair


class AndroidSettingsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        self.ps = self.p / SETTINGS
        self.meta = self.p / (CURSOR + ".meta")
        self.meta.parent.mkdir(parents=True)
        self.ps.parent.mkdir()
        (self.p / "PortPreparation.json").write_text("{}")
        (self.ps.parent / "ProjectVersion.txt").write_bytes(
            b"m_EditorVersion: 2022.3.62f2\r\n"
        )
        self.png = self.p / CURSOR
        self.png.write_bytes(b"original cursor image")
        self.settings = (
            b"PlayerSettings:\r\n  AndroidBundleVersionCode: 0\r\n  bundleVersion: 1.0.3\r\n"
            + CURSOR_REF
            + b"\r\n"
        )
        self.ps.write_bytes(self.settings)
        self.platform = b"  - serializedVersion: 3\n    buildTarget: DefaultTexturePlatform\n    textureFormat: -1\n    textureCompression: 2\n    overridden: 0\n"
        self.win = self.platform.replace(b"DefaultTexturePlatform", b"Standalone")
        self.texture = (
            b"guid: "
            + CURSOR_GUID
            + b"\nTextureImporter:\n  textureType: 0\n  isReadable: 1\n  alphaIsTransparency: 1\n  mipmaps:\n    enableMipMap: 0\n  platformSettings:\n"
            + self.platform
            + self.win
        )
        self.meta.write_bytes(self.texture)
        self.cache = (
            self.p / "Library/Bee/Android/Prj/IL2CPP/Gradle/launcher/build.gradle"
        )
        self.cache.parent.mkdir(parents=True)
        self.cache.write_text("unchanged generated output")

    def test_upgrade_only_code_and_selected_cursor_then_no_writes_on_retry(self):
        self.assertEqual(
            repair(self.p),
            {"previousVersionCode": 0, "versionCode": 1, "cursorImport": "corrected"},
        )
        self.assertEqual(
            self.ps.read_bytes(),
            self.settings.replace(b"VersionCode: 0", b"VersionCode: 1"),
        )
        rgba = self.platform.replace(b"Format: -1", b"Format: 4").replace(
            b"Compression: 2", b"Compression: 0"
        )
        self.assertEqual(
            self.meta.read_bytes(),
            self.texture.replace(b"textureType: 0", b"textureType: 7").replace(
                self.platform, rgba
            ),
        )
        times = [f.stat().st_mtime_ns for f in (self.ps, self.meta)]
        again = repair(self.p)
        self.assertEqual(
            (again["previousVersionCode"], again["cursorImport"]),
            (1, "already configured"),
        )
        self.assertEqual(times, [f.stat().st_mtime_ns for f in (self.ps, self.meta)])
        self.assertEqual(self.cache.read_text(), "unchanged generated output")
        self.assertEqual(self.png.read_bytes(), b"original cursor image")

    def test_preserves_positive_code_and_other_cursor(self):
        data = self.settings.replace(b"VersionCode: 0", b"VersionCode: 317").replace(
            CURSOR_REF, b"  defaultCursor: {fileID: 0}"
        )
        self.ps.write_bytes(data)
        self.assertEqual(repair(self.p)["versionCode"], 317)
        self.assertEqual(self.ps.read_bytes(), data)
        self.assertEqual(self.meta.read_bytes(), self.texture)

    def test_lock_ambiguous_or_unexpected_input_stops_before_writing(self):
        lock = self.p / "Temp/UnityLockfile"
        lock.parent.mkdir()
        lock.touch()
        with self.assertRaisesRegex(ValueError, "Close the Unity Editor"):
            repair(self.p)
        self.assertEqual(self.ps.read_bytes(), self.settings)
        lock.unlink()
        for bad in (
            self.settings + b"  AndroidBundleVersionCode: 99\n",
            self.settings.replace(b": 0\r\n", b": unknown\r\n"),
        ):
            self.ps.write_bytes(bad)
            with self.assertRaisesRegex(ValueError, "AndroidBundleVersionCode"):
                repair(self.p)
            self.assertEqual(self.ps.read_bytes(), bad)
            self.assertEqual(self.meta.read_bytes(), self.texture)
        self.ps.write_bytes(self.settings)
        self.meta.write_bytes(self.texture.replace(CURSOR_GUID, b"x" * 32))
        with self.assertRaisesRegex(ValueError, "texture GUID"):
            repair(self.p)
        self.assertEqual(self.ps.read_bytes(), self.settings)
