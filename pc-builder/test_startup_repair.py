"""Warm-project startup migration: fail closed, preserve user files/cache, resume an interrupted install."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import startup_repair as boot


class StartupRepairTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.p = self.root / "project"
        self.payload = self.root / "payload"
        self.payload.mkdir()

        def put(rel, data):
            f = self.p / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
            return f

        self.put = put
        self.stub, self.new_stub = b"original UI module", b"corrected module"
        manifest = {}
        pins = {}
        for name, guid in boot.STUBS.items():
            rel = "Assets/Plugins/" + name
            put(rel, self.new_stub)
            put(rel + ".meta", ("guid: " + guid + "\nPluginImporter:\n").encode())
            manifest[rel] = boot.sha(self.stub)
            pins[name] = (boot.sha(self.stub), boot.sha(self.new_stub))
        put(
            "PortPreparation.json",
            json.dumps(
                {"retained_clr_dlls_requiring_editor_review": manifest}
            ).encode(),
        )
        put("ProjectSettings/ProjectVersion.txt", b"m_EditorVersion: 2022.3.62f2\n")
        self.cache = put("Library/Bee/sentinel", b"keep")
        self.meta = put("Assets/Menu.unity.meta", b"guid: original scene")
        self.deps = put(
            "Packages/manifest.json",
            b'{"dependencies":{"com.unity.modules.ui":"1.0.0"}}\n',
        )
        self.scene = put(
            "Assets/Menu.unity",
            b"%YAML 1.1\r\n  m_Script: {fileID: 1392445389, guid: d3e719b59ab71ba3f6b398058c866280, type: 3}\r\n  m_OnClick: original\r\n",
        )
        self.game = put(
            "Assets/MainMenu.cs", b"\xef\xbb\xbfprivate void Start()\r\n\t{\r\n\t}\r\n"
        )
        put(boot.BUILD, (Path(boot.__file__).parent / "BuffersPcBuild.cs").read_bytes())
        for f in boot.PAYLOAD.iterdir():
            (self.payload / f.name).write_bytes(f.read_bytes())
        (self.payload / "ui-assets.json").write_text('["Assets/Menu.unity"]')
        (self.payload / "ic_launcher.png").write_bytes(b"icon")
        for name, value in {
            "HOOKS": {
                "Assets/MainMenu.cs": (
                    boot.sha(b"private void Start()\n\t{\n\t}\n"),
                    {"private void Start()": "Boot();"},
                )
            },
            "PINS": pins,
            "PAYLOAD": self.payload,
            "ICON_SHA": boot.sha(b"icon"),
        }.items():
            p = patch.object(boot, name, value)
            p.start()
            self.addCleanup(p.stop)

    def test_upgrade_preserves_original_scene_art_events_and_guid_then_no_writes(self):
        self.assertEqual(boot.repair(self.p)["reboundAssets"], 1)
        self.assertIn(
            b"m_Script: {fileID: 11500000, guid: 4e29b1a8efbd4b44bb3f3716e73f07ff, type: 3}\r\n  m_OnClick: original\r\n",
            self.scene.read_bytes(),
        )
        self.assertTrue(self.game.read_bytes().startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"#if UNITY_ANDROID\r\n\t\tBoot();", self.game.read_bytes())
        self.assertEqual(
            json.loads(self.deps.read_bytes())["dependencies"],
            {"com.unity.modules.ui": "1.0.0", **boot.PACKAGES},
        )
        for name in boot.STUBS:
            self.assertFalse((self.p / "Assets/Plugins" / name).exists())
            self.assertEqual(
                (self.p / "BuffersReferenceOnly" / name).read_bytes(), self.new_stub
            )
        self.assertEqual(self.cache.read_bytes(), b"keep")
        self.assertEqual(self.meta.read_bytes(), b"guid: original scene")
        times = {p: p.stat().st_mtime_ns for p in self.p.rglob("*") if p.is_file()}
        self.assertEqual(boot.repair(self.p)["changedFiles"], 0)
        self.assertEqual(
            times, {p: p.stat().st_mtime_ns for p in self.p.rglob("*") if p.is_file()}
        )

    def test_real_asset_conflict_or_unknown_type_stops_before_first_write(self):
        scene = self.scene.read_bytes()
        deps = self.deps.read_bytes()
        self.put("Assets/BuffersAndroid/GrannyIcon.png", b"local artwork")
        with self.assertRaisesRegex(ValueError, "Conflicting local"):
            boot.repair(self.p)
        self.assertEqual(scene, self.scene.read_bytes())
        self.assertEqual(deps, self.deps.read_bytes())
        self.scene.write_bytes(scene.replace(b"1392445389", b"-12345"))
        with self.assertRaisesRegex(ValueError, "Unknown serialized UI type"):
            boot.repair(self.p)
        self.assertTrue((self.p / "Assets/Plugins/UnityEngine.UI.dll").exists())

    def test_preexisting_backup_and_half_moved_stub_resume_safely(self):
        name = "UnityEngine.UI.dll"
        src = self.p / "Assets/Plugins" / name
        self.put("BuffersReferenceOnly/" + name, src.read_bytes())
        src.unlink()
        self.assertEqual(boot.repair(self.p)["reboundAssets"], 1)
        self.assertEqual(boot.repair(self.p)["changedFiles"], 0)

    def test_editor_lock_or_edited_package_refuses_migration(self):
        lock = self.put("Temp/UnityLockfile", b"in use")
        with self.assertRaisesRegex(ValueError, "Close Unity"):
            boot.repair(self.p)
        lock.unlink()
        self.deps.write_bytes(
            b'{"dependencies":{"com.unity.ugui":"file:my-patched-ugui"}}'
        )
        with self.assertRaisesRegex(ValueError, "Custom Unity package"):
            boot.repair(self.p)
        self.assertTrue((self.p / "Assets/Plugins/UnityEngine.UI.dll").exists())
