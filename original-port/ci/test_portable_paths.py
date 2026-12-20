import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from portable_paths import fix


class RelocationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)
        (self.project / "PortPreparation.json").write_text("{}")
        self.pins = {}
        self.move = {"Assets/AnimationClip/run.anim"}
        for i, name in enumerate(("Run", "run"), 1):
            rel = f"Assets/AnimationClip/{name}.anim"
            data = name.encode()
            guid = f"{i:032x}"
            p = self.project / rel
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_bytes(data)
            p.with_suffix(".anim.meta").write_text(f"guid: {guid}\nuserData: {name}\n")
            self.pins[rel] = (guid, hashlib.sha256(data).hexdigest())

    def test_preserves_both_serialized_objects(self):
        original = (self.project / "Assets/AnimationClip/run.anim.meta").read_bytes()
        rows = fix(self.project, self.pins, self.move)
        self.assertEqual(len(rows), 2)
        self.assertTrue((self.project / "Assets/AnimationClip/Run.anim").is_file())
        self.assertEqual(
            (
                self.project / "Assets/AnimationClip/OriginalCaseDistinct/run.anim.meta"
            ).read_bytes(),
            original,
        )
        self.assertEqual(
            json.loads((self.project / "Diagnostics/case-paths.json").read_bytes())[
                "assets"
            ],
            rows,
        )

    def test_refuses_direct_references_and_modified_assets_before_moving(self):
        p = self.project / "Assets/clip.txt"
        p.write_bytes("Assets/AnimationClip/run.anim".encode("utf-16le"))
        with self.assertRaisesRegex(ValueError, "literal old asset path"):
            fix(self.project, self.pins, self.move)
        p.unlink()
        (self.project / "Assets/AnimationClip/Run.anim").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Unexpected GUID or asset bytes"):
            fix(self.project, self.pins, self.move)
        self.assertFalse(
            (self.project / "Assets/AnimationClip/OriginalCaseDistinct").exists()
        )
