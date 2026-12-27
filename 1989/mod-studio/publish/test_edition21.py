import json,unittest
from pathlib import Path
from feature_evidence import checks_for,observed


class Edition21(unittest.TestCase):
    def test_new_gates_not_retroactive(self):
        self.assertEqual(set(checks_for('26.21'))-set(checks_for('26.20')),{'menu-interaction','song-files'})
        src=Path(__file__).resolve().parents[2]/'checks/results/mod-studio/v26.20/new-features.json'
        rows=json.loads(src.read_bytes());old=rows['native-catalogue']['observation'];observed('native-catalogue',old|dict(edition='26.21'))
        for kind,key in [('boot-check','renderedCaption'),('better-controls','presetFaces')]:
            row=rows[kind]['observation'];observed(kind,row)
            with self.assertRaises(ValueError):observed(kind,row|dict(edition='26.21'))
        with self.assertRaises(ValueError):observed('native-catalogue',old|dict(edition='26.21',editionFiles=[]))
