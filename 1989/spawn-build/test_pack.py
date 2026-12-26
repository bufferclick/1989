import json
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

from build_pack import PROJECT, ROOT, ROOMS, SLOT, build, projects


class SelectorPack(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        base = Path(folder.name)
        self.project = base / PROJECT.name
        self.source = base / 'mods-src/granny-spawn-selector'
        self.pack = base / 'room.roto'
        shutil.copyfile(PROJECT, self.project)
        shutil.copytree(PROJECT.parent / 'mods-src/granny-spawn-selector', self.source)

    def test_project_round_trip(self):
        build(self.project, self.pack)
        with zipfile.ZipFile(self.pack) as z, zipfile.ZipFile(ROOT / '1989/mods/Granny-Spawn-Selector.roto') as expected:
            self.assertEqual(z.namelist(), ['manifest.json', projects.LIBRARY_ICON, SLOT])
            self.assertEqual(z.comment, expected.comment)
            self.assertEqual([(n, z.read(n)) for n in z.namelist()], [(n, expected.read(n)) for n in expected.namelist()])
            self.assertEqual(json.loads(z.read(SLOT)), {'rooms': ROOMS})
        other = self.pack.with_name('second.roto')
        build(self.project, other)
        self.assertEqual(self.pack.read_bytes(), other.read_bytes())
        with self.assertRaises(ValueError):
            build(self.project, self.pack)

    def test_ordinary_editor_builds_same_data_without_game_branding(self):
        projects.build(projects.load(self.project), self.pack)
        with zipfile.ZipFile(self.pack) as z:
            self.assertEqual(set(z.namelist()), {'manifest.json', SLOT, projects.LIBRARY_ICON})
            self.assertEqual(z.read(projects.LIBRARY_ICON), (self.source/projects.LIBRARY_ICON).read_bytes())
            self.assertEqual(json.loads(z.read('manifest.json'))['creator'], 'bufferclick')
        with self.assertRaisesRegex(ValueError, 'alone'):
            projects.check_slots({projects.LIBRARY_ICON:(self.source/projects.LIBRARY_ICON).read_bytes()})

    def test_wrong_or_extra_content_never_builds(self):
        for bad in ({'rooms': ROOMS[::-1]}, {'rooms': ROOMS[:3]}, {'rooms': ROOMS, 'callback': 'x'}, {'offset': 0}):
            (self.source / SLOT).write_text(json.dumps(bad))
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                build(self.project, self.pack)
            self.assertFalse(self.pack.exists())
        (self.source / SLOT).write_text(json.dumps({'rooms': ROOMS}))
        (self.source / 'overlay/options/another.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'cannot apply'):
            build(self.project, self.pack)
        self.assertFalse(self.pack.exists())

    def test_project_must_agree_with_source(self):
        obj = json.loads(self.project.read_text())
        self.project.write_text(json.dumps(obj | {'version': '9.9'}))
        with self.assertRaisesRegex(ValueError, 'same mod'):
            build(self.project, self.pack)
        self.assertFalse(self.pack.exists())


if __name__ == '__main__':
    unittest.main()
