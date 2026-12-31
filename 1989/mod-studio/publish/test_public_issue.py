import io
from pathlib import Path
import unittest
from unittest.mock import patch
import warnings
import zipfile
from public_issue import BRANCH, BUILDER, REPO, checked_members, check_source, verify_android


class PublicIssueTest(unittest.TestCase):
    def archive(self, names):
        data=io.BytesIO()
        with warnings.catch_warnings(), zipfile.ZipFile(data,'w') as z:
            warnings.simplefilter('ignore', UserWarning)
            for n in names:z.writestr(n,n.encode())
        return data.getvalue()

    def test_only_two_members_can_leave_the_artifact(self):
        self.assertEqual(checked_members(self.archive(['private/test-game.apk','1989.apk','record.json'])),[b'1989.apk',b'record.json'])
        for members in [['other/1989.apk','record.json'],['1989.apk','1989.apk','record.json'],['1989.apk']]:
            with self.subTest(members=members),self.assertRaises(ValueError):checked_members(self.archive(members))

    def test_no_foreign_source_or_pr_build(self):
        run=dict(event='push',path=BUILDER,head_repository=dict(full_name=REPO),head_branch=BRANCH,head_sha='a'*40)
        check_source(run,BUILDER,run['head_sha'])
        for change in [dict(event='pull_request'),dict(head_repository=dict(full_name='other/repo')),dict(head_sha='b'*40)]:
            with self.assertRaises(ValueError):check_source(run|change,BUILDER,run['head_sha'])

    def test_apk_requires_original_signer_package_and_higher_edition(self):
        fp='1'*64;cert='Signer #1 certificate SHA-256 digest: '+fp
        identity="package: name='app.buffer.n1989.player' versionCode='26022' versionName='26.22'\napplication-label:'1989'\nsdkVersion:'26'\nlaunchable-activity: name='app.buffer.n1989.studio.ModStudio'"
        def verify(c,s):
            with patch('public_issue.subprocess.check_output', side_effect=[c,s]):verify_android(Path('1989.apk'),Path('tools'),'26.22',fp)
        verify(cert,identity)
        for c,s in [(cert.replace(fp,'0'*64),identity),(cert,identity.replace("player'","player.rehearsal'")),(cert,identity.replace('26022','26021')),(cert,identity+'\napplication-debuggable')]:
            with self.assertRaises(ValueError):verify(c,s)
