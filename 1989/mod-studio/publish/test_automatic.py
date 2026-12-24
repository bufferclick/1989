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

    def test_release_request_and_corrected_edition(self):
        before,sha,failed_sha='a'*40,'b'*40,'c'*40
        with patch.object(a.subprocess,'check_output',return_value='26.15'),patch.object(a,'api',side_effect=AssertionError):
            a.request(before,sha,'26.16')  # ordinary bump needs no retry ticket or API lookup
        with tempfile.TemporaryDirectory() as t,patch.object(a.subprocess,'check_output',return_value='26.16'),patch.object(a,'HERE',Path(t)):
            p=Path(t)/'retry.json'; p.write_text(json.dumps({'edition':'26.16','retryOf':321}))
            r=dict(head_sha=failed_sha,path='.github/workflows/1989-auto-player-release.yml',event='push',conclusion='failure',head_branch=a.BRANCH,head_repository={'full_name':a.REPO})
            for change in ({'path':'other.yml'},{'conclusion':'success'},{'head_sha':sha},{'head_branch':'main'},{'head_repository':{'full_name':'other/repo'}}):
                with patch.object(a,'api',return_value=r|change),self.assertRaises(ValueError):a.request(before,sha,'26.16')
            with patch.object(a,'api',return_value=r) as api,patch.object(a.subprocess,'run') as git:
                a.request(before,sha,'26.16');api.assert_called_once_with('actions/runs/321')
                git.assert_called_once_with(['git','merge-base','--is-ancestor',failed_sha,sha],check=True)
                p.write_text(json.dumps({'edition':'26.17','retryOf':321}))
                with self.assertRaises(ValueError):a.request(before,sha,'26.16')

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
