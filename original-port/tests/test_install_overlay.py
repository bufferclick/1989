import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from install_overlay import install, sha


class Overlay(unittest.TestCase):
    def test_fail_before_modifying_then_idempotent_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "game"
            package = root / "patch"
            (project / "Assets").mkdir(parents=True)
            (project / "ProjectSettings").mkdir()
            (project / "ProjectSettings/ProjectVersion.txt").write_text(
                "m_EditorVersion: 2022.3.62f2\n"
            )
            (package / "ExportedProject/Assets").mkdir(parents=True)
            files = {}
            for name in ["Assets/Game.cs", "Assets/Other.cs"]:
                p = project / name
                p.write_text("old")
                meta = p.with_suffix(".cs.meta")
                meta.write_text("guid")
                src = package / "ExportedProject" / name
                src.write_text("patched")
                files[name] = {
                    "base": sha(p),
                    "patched": sha(src),
                    "original_meta": sha(meta),
                }
            (package / "changed-files.json").write_text(json.dumps(files))
            (project / "Assets/Other.cs").write_text("user changes")
            with self.assertRaises(ValueError):
                install(project, package)
            self.assertEqual((project / "Assets/Game.cs").read_text(), "old")
            (project / "Assets/Other.cs").write_text("old")
            self.assertEqual(install(project, package, dry_run=True), 2)
            self.assertEqual(install(project, package), 2)
            self.assertEqual(install(project, package), 0)
            self.assertEqual((project / "Assets/Game.cs.meta").read_text(), "guid")
