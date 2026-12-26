import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from repair_compute import HERE, compute_meta, ref_plan, sources


class PostFxRepair(unittest.TestCase):
    def test_pinned_source_matches_all_exported_kernels_and_includes(self):
        manifest = json.loads((HERE / "manifest.json").read_bytes())
        files = sources(manifest)
        self.assertEqual(
            sum(len(v["kernels"]) for v in manifest["inputs"].values()), 47
        )
        self.assertEqual(len([p for p in files if p.endswith(".compute")]), 11)
        self.assertTrue(
            all(b"Packages/com.unity.postprocessing/" not in x for x in files.values())
        )
        # A mismatched upstream file is never silently accepted.
        manifest["source_sha256"]["StdLib.hlsl"] = hashlib.sha256(b"other").hexdigest()
        with self.assertRaisesRegex(ValueError, "Wrong upstream"):
            sources(manifest)

    def test_native_asset_to_importer_keeps_guid_and_bundle(self):
        guid = "a" * 32
        meta = f"fileFormatVersion: 2\nguid: {guid}\nNativeFormatImporter:\n  mainObjectFileID: 7200000\n  assetBundleName: mybundle\n".encode()
        result = compute_meta(meta, guid)
        self.assertIn(b"ComputeShaderImporter:\n", result)
        self.assertIn(b"assetBundleName: mybundle", result)
        self.assertNotIn(b"NativeFormatImporter", result)
        with self.assertRaisesRegex(ValueError, "GUID"):
            compute_meta(meta, "b" * 32)

    def test_only_compatible_references_are_retyped(self):
        guid = "a" * 32
        other = "f" * 32
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            p = project / "Assets/test.asset"
            p.parent.mkdir()
            p.write_text(
                f"%YAML 1.1\nfoo: {{fileID: 7200000, guid: {guid},\n  type: 2}}\nbar: {{fileID: 9, guid: {other}, type: 2}}\n"
            )
            n, changes = ref_plan(project, {guid}, repaired=False)
            self.assertEqual(n[guid], 1)
            self.assertEqual(
                changes[p], p.read_bytes().replace(b"  type: 2}", b"  type: 3}", 1)
            )
            p.write_bytes(changes[p])
            self.assertFalse(ref_plan(project, {guid}, repaired=True)[1])
            p.write_bytes(p.read_bytes().replace(b"7200000", b"7200002"))
            with self.assertRaisesRegex(ValueError, "Unexpected compute reference"):
                ref_plan(project, {guid}, repaired=False)
