"""Offline tests for the version-bump promotion path; no tags, tokens or uploads."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import automatic as a
from run_evidence import outputs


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

    def test_next_bump_without_a_checked_in_predecessor_receipt(self):
        # A future bump may precede the docs commit. Exercise the public proof
        # fallback offline, including a truncated download and a newer public tag.
        tag='1989-player-v26.16'; digest='1'*64
        record={'manager':dict(package='app.buffer.n1989.player',versionName='26.16',versionCode=26016,bytes=1234,sha256=digest)}
        raw=json.dumps(record).encode(); proof=dict(name='tested-player.json',state='uploaded',size=len(raw),digest='sha256:'+hashlib.sha256(raw).hexdigest(),browser_download_url=f'https://github.com/{a.REPO}/releases/download/{tag}/tested-player.json')
        apk=dict(name='1989.apk',state='uploaded',size=1234,digest='sha256:'+digest)
        refs=[{'ref':'refs/tags/'+tag}]
        routes={'git/matching-refs/tags/1989-player-v':refs,'releases/tags/'+tag:dict(tag_name=tag,draft=False,prerelease=False,assets=[proof,apk])}
        with tempfile.TemporaryDirectory() as t,patch.object(a,'RESULTS',Path(t)),patch.object(a,'api',side_effect=routes.__getitem__),patch.object(a,'check_player_proof') as check_device:
            def download(data):
                def write(args,check):
                    self.assertEqual(args[:-1],['gh','release','download',tag,'-R',a.REPO,'-p','tested-player.json','-D']); self.assertTrue(check)
                    (Path(args[-1])/'tested-player.json').write_bytes(data)
                return write
            with patch.object(a.subprocess,'run',side_effect=download(raw)):
                self.assertEqual(a.previous_record('26.16'),raw);check_device.assert_called_once_with(record)
            with patch.object(a.subprocess,'run',side_effect=download(raw[:-1])),self.assertRaises(ValueError):a.previous_record('26.16')
            # A stale local handoff must not make an already-superseded version current.
            refs.append({'ref':'refs/tags/1989-player-v26.17'})
            with patch.object(a.subprocess,'run',side_effect=AssertionError),self.assertRaises(ValueError):a.previous_record('26.16')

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

class Rerun(unittest.TestCase):
    def test_copies_without_annotations_and_retained_failed_artifact(self):
        run={'id':41,'head_sha':'c'*40,'run_attempt':2}
        def job(i,n,a,start,end,result):return dict(id=i,name=n,run_id=run['id'],head_sha=run['head_sha'],run_attempt=a,started_at=start,completed_at=end,conclusion=result)
        b=job(101,'build',1,'01:00','01:30','success');r=job(102,'rooms',1,'01:31','01:40','failure');cb=b|{'id':201,'run_attempt':2};cr=job(202,'rooms',2,'01:55','02:05','success');history=[b,r,cb,cr]
        def archive(i,n,t):return dict(id=i,name=n,created_at=t,workflow_run={'id':41})
        apk=archive(301,'apk','01:29');failed=archive(302,'screens','01:39');passed=archive(303,'screens','02:04')
        def resolve(artifacts,hist=history,count=None):
            pages={'run/jobs':{'jobs':[cb,cr]},'run/jobs?filter=all&per_page=100':{'jobs':hist,'total_count':len(hist) if count is None else count},'run/artifacts':{'artifacts':artifacts}}
            return outputs(pages.__getitem__,'run',run,{'build','rooms'},{'apk':'build','screens':'rooms'})
        selected,assets=resolve([apk,failed,passed]);self.assertEqual(selected,{'build':b,'rooms':cr});self.assertEqual(assets,{'apk':apk,'screens':passed})
        for arr in ([apk,failed],[apk,failed,passed,passed],[apk,archive(304,'screens','01:47'),passed],[apk,passed,archive(305,'other','02:04')],[apk,passed|{'workflow_run':{'id':42}}]):
            with self.assertRaises(ValueError):resolve(arr)
        with self.assertRaises(ValueError):resolve([apk,passed],count=101)
        with self.assertRaises(ValueError):resolve([apk,failed,passed],[b|{'head_sha':'a'*40},r,cb,cr])

if __name__=='__main__':unittest.main()
