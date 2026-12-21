import tempfile
import unittest
from pathlib import Path

import font_atlases as atlas


class FontAtlasTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.p = Path(td.name)
        self.write("PortPreparation.json", b"{}")
        self.write(
            "ProjectSettings/ProjectVersion.txt", b"m_EditorVersion: 2022.3.62f2\n"
        )
        self.cache = self.write("Library/Bee/sentinel", b"warm")
        self.fonts = []
        self.mats = []
        for name, (guid, variants) in atlas.FONTS.items():
            raw = ("{fileID: 2800000, guid: " + guid + ", type: 3}").encode()
            self.fonts.append(
                self.write(
                    atlas.RES + name + ".asset",
                    b"%YAML 1.1\r\n  m_Script: {fileID: 11500000, guid: 71c1514a6bd24e1e882cebbe1904ce04, type: 3}\r\n  m_AtlasPopulationMode: 1\r\n  m_ClearDynamicDataOnBuild: 1\r\n  m_GlyphTable: []\r\n  m_CharacterTable: []\r\n  m_AtlasTextures:\r\n  - "
                    + raw
                    + b"\r\n",
                )
            )
            for suffix in variants:
                self.mats.append(
                    self.write(
                        atlas.RES + name + suffix + ".mat",
                        b"  m_Texture: "
                        + raw.replace(b", type:", b",\r\n    type:")
                        + b"\r\n",
                    )
                )

    def write(self, name, data):
        f = self.p / name
        f.parent.mkdir(exist_ok=True, parents=True)
        f.write_bytes(data)
        return f

    def test_exact_consumers_only_and_idempotent_after_unity_saves_native_texture(self):
        before = {p: p.read_bytes() for p in self.fonts + self.mats}
        other = self.write(atlas.RES + "LiberationSans SDF.asset", b"unrelated")
        self.assertEqual(
            atlas.repair(self.p),
            {"installed": 4, "referencesChecked": 17, "changedFiles": 25},
        )
        for p, data in before.items():
            prefix, suffix = data.rsplit(b"type: 3}", 1)
            self.assertEqual(p.read_bytes(), prefix + b"type: 2}" + suffix)
        tex = self.p / (atlas.DEST + "Anton SDF Atlas.asset")
        tex.write_bytes(tex.read_bytes().replace(b"m_Width: 0", b"m_Width: 1024"))
        mtimes = {f: f.stat().st_mtime_ns for f in self.p.rglob("*") if f.is_file()}
        self.assertEqual(atlas.repair(self.p)["changedFiles"], 0)
        self.assertEqual(
            mtimes, {f: f.stat().st_mtime_ns for f in self.p.rglob("*") if f.is_file()}
        )
        self.assertEqual(other.read_bytes(), b"unrelated")
        self.assertEqual(self.cache.read_bytes(), b"warm")

    def test_refuse_collision_or_populated_font_before_writing_any_files(self):
        guid = atlas.FONTS["Anton SDF"][0]
        other = self.write("Assets/Other.png.meta", f"guid: {guid}\n".encode())
        with self.assertRaisesRegex(ValueError, "already belongs"):
            atlas.repair(self.p)
        other.unlink()
        self.fonts[-1].write_bytes(
            self.fonts[-1]
            .read_bytes()
            .replace(b"m_GlyphTable: []", b"m_GlyphTable:\n  - m_Index: 3")
        )
        with self.assertRaisesRegex(ValueError, "populated"):
            atlas.repair(self.p)
        self.assertFalse((self.p / atlas.DEST).exists())
        self.assertNotIn(b"type: 2}", self.mats[0].read_bytes())

    def test_unexpected_preset_or_lock_keeps_existing_inputs(self):
        self.mats[-1].write_bytes(b"local preset")
        lock = self.write("Temp/UnityLockfile", b"held")
        with self.assertRaisesRegex(ValueError, "Close Unity"):
            atlas.repair(self.p)
        lock.unlink()
        with self.assertRaisesRegex(ValueError, "Unexpected TMP atlas reference"):
            atlas.repair(self.p)
        self.assertEqual(self.mats[-1].read_bytes(), b"local preset")
        self.assertFalse((self.p / atlas.DEST).exists())
