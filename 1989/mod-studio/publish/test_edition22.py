"""An issued 26.21 receipt cannot certify a live layout or v26.22 playback."""
import json, unittest
from pathlib import Path
from feature_evidence import observed
from repair_upgrade import check_players
from retention_evidence import retention

ROOT=Path(__file__).resolve().parents[2]/'checks/results/mod-studio/v26.21'

class Edition22(unittest.TestCase):
    def test_feature_gates_do_not_relabel_public_proof(self):
        rows=json.loads((ROOT/'new-features.json').read_bytes())
        for kind in ('better-controls','song-files','menu-interaction','boot-check'):
            public=rows[kind]['observation'];observed(kind,public)
            with self.subTest(kind=kind),self.assertRaises((ValueError,KeyError)):
                observed(kind,public|dict(edition='26.22'))

    def test_requires_actual_public_predecessor_and_retained_gles_choice(self):
        public=json.loads((ROOT/'record.json').read_bytes())['manager']
        candidate=public|dict(versionCode=26022,versionName='26.22',sha256='a'*64)
        check_players(public,candidate,public,'26.22')
        with self.assertRaises(AssertionError):check_players(public|dict(versionCode=26020),candidate,public,'26.22')
        src=json.loads((ROOT/'populated-save.json').read_bytes())
        row=src|dict(fromEdition='26.21',toEdition='26.22',oldPlayer=public['sha256'],devPlayer=candidate['sha256'],oldHostExportOnly=False,oldSavedRenderer='OpenGL ES 3',newSelectedRenderer='OpenGL ES 3')
        art=dict(name='populated-save-retention',expired=False,size_in_bytes=1024,digest='sha256:'+'c'*64,id=75)
        def read(value):return retention(lambda _:[dict(title='Populated 26.21 repair upgrade',annotation_level='notice',message=json.dumps(value))],76,art,src['source'],src['run'],public,candidate)
        self.assertEqual(read(row)['observation'],row)
        for change in [dict(oldHostExportOnly=True),dict(newSelectedRenderer='Auto'),dict(afterOwned=False),dict(fromEdition='26.20')]:
            with self.subTest(change=change),self.assertRaises(ValueError):read(row|change)
