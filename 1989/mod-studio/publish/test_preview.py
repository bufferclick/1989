"""Offline release boundary tests. Fixtures are inert ZIPs, never signed or uploaded."""
import io
import unittest
import zipfile

import preview as p


class Preview(unittest.TestCase):
    def setUp(self):
        self.old, self.new = '26.15', '26.16'
        self.feed = dict(schema=1, channel='stable', package=p.PLAYER, version=self.old, versionCode=26015, signerSha256='1'*64)
        self.m = dict(package=p.PLAYER+'.preview2616', versionName=self.new, versionCode=26016, minSdk='28', label='1989',
                      launcher=p.LAUNCHER, unityLibrary=False, il2cppLibrary=False, signerSha256=['2'*64], bytes=8, sha256='3'*64)

    def test_version_bump_or_explicit_same_edition_only(self):
        p.check_request(self.old, self.new, None)
        p.check_request(self.new, self.new, dict(edition=self.new,attempt=1))
        for old, ticket in [('26.17',dict(edition=self.new, attempt=1)), (self.new,None),
                            (self.new,dict(edition=self.old,attempt=1)), (self.new,dict(edition=self.new,attempt=0))]:
            with self.assertRaises(ValueError): p.check_request(old,self.new,ticket)

    def test_numbered_identity_never_accepts_stable_fixture_or_owner_signer(self):
        def validate(m): p.check_identity(m, self.feed, self.old, self.new)
        validate(self.m)
        for change in [dict(package=p.PLAYER), dict(package=p.PLAYER+'.rehearsal'), dict(package=p.PLAYER+'.preview2615'),
                       dict(signerSha256=[self.feed['signerSha256']]), dict(launcher='.Desk'), dict(versionCode=26015), dict(unityLibrary=True)]:
            with self.assertRaises(ValueError): validate(self.m|change)

    def test_only_reviewed_assets_no_packs_games_or_keys(self):
        def data(name):
            b=io.BytesIO()
            with zipfile.ZipFile(b,'w') as z:
                z.writestr('AndroidManifest.xml',b'inert'); z.writestr(name,b'example')
            return b.getvalue()
        p.check_apk(data('assets/profile.json'))
        for name in ('assets/unknown.bin','res/raw/game.apk','assets/mod.roto','test.jks','test.p12','res/raw/signing.pk8'):
            with self.assertRaises(ValueError): p.check_apk(data(name))

    def test_public_prerelease_only_exact_device_bytes_and_one_asset(self):
        t=p.tag(self.new); data=b'example'; self.assertFalse(t.startswith('1989-player-v'))
        a=dict(name=p.NAME,state='uploaded',size=len(data),digest='sha256:'+p.sha(data),browser_download_url=p.asset_url(t,p.NAME))
        rel=dict(tag_name=t,draft=False,prerelease=True,assets=[a]); p.verify_hosted(rel,self.new,data)
        for change in [dict(tag_name='1989-player-v26.16'), dict(draft=True), dict(prerelease=False),
                       dict(assets=[a,dict(name='latest.json')]), dict(assets=[a|dict(state='new')]), dict(assets=[a|dict(digest='sha256:'+'0'*64)])]:
            with self.assertRaises(ValueError): p.verify_hosted(rel|change,self.new,data)
        n=p.notes(dict(source='4'*40,run=17,baseline=self.feed,manager=self.m))
        self.assertIn('side-by-side',n); self.assertIn('rehearsal',n); self.assertIn('four-room',n)
        self.assertIn(p.asset_url(t,p.NAME),n)


if __name__ == '__main__': unittest.main()
