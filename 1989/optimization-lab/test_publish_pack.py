import unittest
from publish_pack import uploaded, verify_update


class StandaloneMod(unittest.TestCase):
    def test_ota_must_be_the_tested_stable_player(self):
        old = dict(package='app.buffer.n1989.player', versionName='26.16', sha256='a'*64, signerSha256=['s'])
        new = old | dict(versionName='26.17', sha256='b'*64)
        event = dict(automaticDownload=True, androidConsent=True, package=old['package'], previousVersion='26.16',
                     version='26.17', versionCode=26017, previous=old['sha256'], installed=new['sha256'])
        verify_update({'manager': new}, old, event)
        for changes in [{'automaticDownload': False}, {'installed': old['sha256']}, {'package': old['package']+'.rehearsal'}, {'androidConsent': False}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                verify_update({'manager': new}, old, event | changes)
        with self.assertRaises(ValueError):
            verify_update({'manager': new | {'signerSha256': ['other']}}, old, event)

    def test_only_an_exact_anonymous_release_asset(self):
        name, tag, sha = 'GrannyOptimized.roto', 'roto-mods-26.17', 'e'*64
        url = f'https://github.com/bufferclick/1989/releases/download/{tag}/{name}'
        asset = dict(name=name, size=15423, digest='sha256:'+sha, state='uploaded', browser_download_url=url)
        release = dict(draft=False, prerelease=False, tag_name=tag, assets=[asset])
        self.assertEqual(uploaded(release, tag, name, 15423, sha), url)
        for bad in [release | {'prerelease': True}, release | {'draft': True}, release | {'assets': [asset, asset]},
                    release | {'assets': [asset | {'size': 1}]}, release | {'assets': [asset | {'browser_download_url': url+'?'}]}]:
            with self.assertRaises(ValueError):
                uploaded(bad, tag, name, 15423, sha)


if __name__ == '__main__':
    unittest.main()
