import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import caption_snapshot as snap


class CaptionSnapshotTest(unittest.TestCase):
    def test_only_manual_apk_and_never_replace_an_existing_tag(self):
        for exists in (False, True):
            def api(route):
                if route == 'git/ref/heads/'+snap.BRANCH: return {'object': {'sha': 'publication'}}
                self.assertEqual(route, 'git/matching-refs/tags/'+snap.TAG)
                return [{'ref': 'refs/tags/'+snap.TAG}] if exists else []
            env = dict(GITHUB_REPOSITORY=snap.REPO, GITHUB_REF='refs/heads/'+snap.BRANCH,
                       RUNNER_ENVIRONMENT='github-hosted', GITHUB_SHA='publication', ANDROID_HOME='/android')
            with self.subTest(exists=exists), TemporaryDirectory() as d, patch.dict(os.environ, env), \
                 patch.object(snap, 'require_public_repository'), patch.object(snap.subprocess, 'run'), \
                 patch.object(snap, 'player', return_value=(b'APK', 'signer')), patch.object(snap, 'verify_android') as verify, \
                 patch.object(snap, 'api', side_effect=api), patch.object(snap, 'gh') as write, patch.object(snap, 'check_public') as read:
                folder = Path(d); app = folder/'1989.apk'; snap.issue(folder)
                verify.assert_called_once_with(app, Path('/android/build-tools/35.0.0'), '26.22', 'signer')
                if exists: write.assert_not_called()
                else:
                    args = write.call_args.args
                    self.assertFalse(snap.TAG.startswith('1989-player-v'))
                    self.assertEqual(args[:5], ('release', 'create', snap.TAG, str(app), '--repo'))
                    self.assertEqual(args[args.index('--target')+1], snap.SOURCE)
                    self.assertIn('--prerelease', args); self.assertIn('--latest=false', args)
                read.assert_called_once_with(snap.TAG, snap.SOURCE, [app], folder, prerelease=True)

    def test_snapshot_cannot_be_verified_as_stable_or_vice_versa(self):
        from public_issue import check_public
        for expected in (False, True):
            release = dict(tag_name=snap.TAG, draft=False, prerelease=not expected)
            with patch('public_issue.api', return_value=release), self.assertRaisesRegex(ValueError, 'Unexpected public release'):
                check_public(snap.TAG, snap.SOURCE, [], Path('.'), prerelease=expected)
