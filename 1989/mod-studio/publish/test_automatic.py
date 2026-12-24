"""Offline tests for the version-bump promotion path; no tags, tokens or uploads."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import automatic as a


class Promotion(unittest.TestCase):
    def test_exact_workflow_commit_branch_origin_and_event(self):
        r=dict(id=12,path=a.WORKFLOWS['mod-studio'],head_sha='a'*40,head_branch=a.BRANCH,head_repository={'full_name':a.REPO},event='push')
        for changes in [dict(head_sha='b'*40),dict(head_branch='main'),dict(event='pull_request'),dict(head_repository={'full_name':'other/repo'}),dict(path=a.WORKFLOWS['mod-studio']+'.old')]:
            self.assertEqual(a.runs_for([r|changes],r['head_sha']),{})
        self.assertEqual(a.runs_for([r],r['head_sha']),{'mod-studio':12})
        with self.assertRaises(ValueError):a.runs_for([r,r|dict(id=13)],r['head_sha'])

    def test_materialize_only_bound_receipts(self):
        # Non-Android JSON fixture. No APK or signing material can cross this selection.
        with tempfile.TemporaryDirectory() as t:
            t=Path(t);d=t/'in';d.mkdir();here=t/'publish';here.mkdir();results=t/'results';sha='1'*40
            rec=dict(run=23,source=sha,manager=dict(versionName='26.16',sha256='2'*64));raw=json.dumps(rec).encode()
            prov=dict(source=sha,run=23,clockComparison=24,artifact=25,sha256={'record.json':hashlib.sha256(raw).hexdigest()});edition=dict(run=23,source=sha,clockComparison=24,artifact=25,tag='1989-player-v26.16',channel='stable',apkSha256='2'*64)
            for n,v in [('record',rec),('edition',edition),('provenance',prov),('clocks',{}),('release-selector',{}),('previous-record',{'manager':{'versionName':'26.15'}})]:
                (d/(n+'.json')).write_text(json.dumps(v))
            with patch.object(a,'identity',return_value=sha),patch.object(a,'pair',return_value=('26.15','26.16')),patch.object(a,'HERE',here),patch.object(a,'RESULTS',results):
                (d/'not-allowed.py').write_text('Unexpected input')
                a.apply(d);self.assertEqual((results/'v26.16/record.json').read_bytes(),raw);self.assertFalse((results/'v26.16/not-allowed.py').exists())
                for k,v in [('source','b'*40),('channel','preview'),('tag','1989-player-v26.15'),('artifact',26),('clockComparison',100),('apkSha256','f'*64)]:
                    (d/'edition.json').write_text(json.dumps(edition|{k:v}))
                    with self.assertRaises(ValueError,msg=k):a.apply(d)
                (d/'edition.json').write_text(json.dumps(edition));(d/'record.json').write_bytes(raw+b' ')
                with self.assertRaises(ValueError):a.apply(d)

if __name__=='__main__':unittest.main()
