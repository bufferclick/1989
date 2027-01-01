import io, json, unittest, zipfile
from copy import deepcopy
from unittest.mock import patch
from reviewed_26_23 import member, upgraded, replay_record
from release_mods import reviewed_origin


class ReplayTest(unittest.TestCase):
    def test_no_directory_or_partial_apk(self):
        data=io.BytesIO()
        with zipfile.ZipFile(data,'w') as z:z.writestr('private/1989.apk',b'ab');z.writestr('1989.apk',b'cd')
        with zipfile.ZipFile(data) as z:
            self.assertEqual(member(z,'1989.apk',2),b'cd')
            with self.assertRaises(ValueError):member(z,'1989.apk',1)
            with self.assertRaises(ValueError):member(z,'other.apk',3)

    def test_requires_two_first_plays_same_populated_game(self):
        ticket=dict(run=10,source='c'*40,apkSha256='b'*64);prior=dict(sha256='a'*64)
        output=dict(first=1,asked=2,afterReply=3);before=dict(package='app.buffer.n1989.grannylegacy.modded',sha256='1'*64,signerSha256=['s'])
        entry=dict(pid=12,coldPid=34,selected='OpenGL ES 3',output=output,coldOutput=dict(first=4,asked=5,afterReply=6))
        row=dict(previous='26.22',edition='26.23',source=ticket['source'],run=10,oldPlayer=prior['sha256'],newPlayer=ticket['apkSha256'],before=before,after=before|dict(sha256='2'*64,installerHandoff=entry),gameAfterPlayerUpdate=before['sha256'],repair=dict(beforeBalance=937,afterBalance=937,beforeOwned=True,afterOwned=True,coldPlayable=True,coldGameplay=dict(pid=34)))
        upgraded(row,ticket,prior)
        for keys,v in [(('newPlayer',),'wrong'),(('after','installerHandoff','coldOutput','asked'),0),(('repair','afterBalance'),0),(('after','signerSha256'),['other'])]:
            bad=deepcopy(row);p=bad
            for k in keys[:-1]:p=p[k]
            p[keys[-1]]=v
            with self.assertRaises(ValueError):upgraded(bad,ticket,prior)

    def test_no_record_from_fixture_or_another_run(self):
        m=dict(sha256='a'*64,package='app.buffer.n1989.player');record=dict(source='a'*40,run=4,api=34,manager=m|{'package':m['package']+'.rehearsal'})
        t=dict(replays=dict(player=dict(run=4,source='a'*40),touch=dict(run=5,source='c'*40)))
        with self.assertRaises(ValueError):replay_record(record,{},t,m,'b'*40,9)
        with self.assertRaises(ValueError):replay_record(record|{'manager':m,'run':5},{},t,m,'b'*40,9)

    def test_review_job_is_not_the_release_commit(self):
        t=dict(edition='26.23',previous='26.22',source='b'*40,run=5,qualificationRun=7,apkSha256='a'*64,
               replays=dict(player=dict(source='c'*40,run=9),touch=dict(source='d'*40,run=11)))
        r=dict(source='c'*40,run=9,manager=dict(sha256='a'*64),apkBuild=dict(source='b'*40,run=5),
               qualification=dict(issuedBy='explicit reviewed publication',conclusion='failure',automatic=7,publicationSource='e'*40,publicationRun=13,replays=t['replays']))
        reviewed_origin(r,t,'26.23','e'*40,13)
        for change in [dict(source='e'*40),dict(manager=dict(sha256='0'*64)),dict(apkBuild=dict(source='c'*40,run=9))]:
            with self.assertRaises(ValueError):reviewed_origin(r|change,t,'26.23','e'*40,13)
        with self.assertRaises(ValueError):reviewed_origin(r,t,'26.23','c'*40,13)
        with self.assertRaises(ValueError):reviewed_origin(r,t,'26.23','e'*40,12)
