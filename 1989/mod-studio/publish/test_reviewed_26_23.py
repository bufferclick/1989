import io, json, unittest, zipfile
from copy import deepcopy
from unittest.mock import patch
from reviewed_26_23 import member, upgraded, replay_record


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
        with self.assertRaises(ValueError):replay_record(record,{}, {},m,'a'*40,4)
        with self.assertRaises(ValueError):replay_record(record|{'manager':m},{}, {},m,'a'*40,5)
