import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from metrics import summarize
from read_archive import TAKES, read_archive


class Archive(unittest.TestCase):
    def test_uses_exact_archive_and_observation(self):
        stamps = [1 + i * 10**9 for i in range(15)]
        cond = dict(summarize(stamps), limit='finite 144', limitText='FPS Limit (144)', pauseObservedMs=[8, 9, 10])
        record = dict(source='test', run=1, conditions={take: cond for take in TAKES}, restored=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'frames.zip'
            with ZipFile(path, 'w') as archive:
                for take in TAKES:
                    archive.writestr(take + '-timestamps.json', json.dumps(stamps))
                archive.writestr('benchmark.json', json.dumps(record))
            selection = dict(test=record, run=1, source='test', artifact={
                'size_in_bytes': path.stat().st_size, 'digest': 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest()})
            table, traces = read_archive(selection, path)
            self.assertEqual(traces['A2'], stamps)
            self.assertIn('off 1.00 FPS; on 1.00 FPS', table)
            with self.assertRaisesRegex(ValueError, 'selected device observation'):
                read_archive(selection | {'test': record | {'restored': False}}, path)
            selection['artifact']['digest'] = 'sha256:' + '0' * 64
            with self.assertRaisesRegex(ValueError, 'differs from the selected'):
                read_archive(selection, path)


if __name__ == '__main__':
    unittest.main()
