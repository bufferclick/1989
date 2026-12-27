"""Offline checks of pack identity and publication guards. No upload, tag, or APK."""
import json
import shutil
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import release_mods as pub
from upgrade_pair import credits_input


class OfficialBatch(unittest.TestCase):
    def test_actual_files_rebuild_and_credits_keep_the_issued_family(self):
        cfg=pub.spec()
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'out';out.mkdir()
            if cfg['tag']=='roto-mods-26.18':
                # Replay the issued batch in an isolated tree. The live publisher
                # must NOT fall back to an archive when asked for a retired pack.
                root=Path(t)/'tree';mods=root/'1989/mods';projects=root/'1989roto';mods.mkdir(parents=True);projects.mkdir()
                receipt=json.loads((pub.ROOT/'1989/checks/results/mod-studio/v26.18/delivery.json').read_bytes())
                for folder in ('better-controls','no-start-credits','textures'):
                    shutil.copytree(pub.ROOT/'1989roto/mods-src'/folder,projects/'mods-src'/folder)
                for n in cfg['packs']:
                    src=(pub.HERE.parent/'ci/fixtures/public-26.19' if n==pub.CREDITS_NAME else pub.ROOT/'1989/mods')/n
                    project=Path(n).with_suffix('.1989project');shutil.copyfile(src,mods/n);shutil.copyfile(pub.ROOT/'1989roto'/project,projects/project)
                with patch.object(pub,'ROOT',root):rows=pub.batch(out,cfg)
                for n,r in zip(cfg['packs'],rows,strict=True):
                    self.assertEqual(receipt['assets'][cfg['tag']][n],dict(size=r['bytes'],digest='sha256:'+r['sha256'],browser_download_url=r['file']))
                self.assertEqual(receipt['observed'],[[r[k] for k in ('id','bundleId','version')] for r in rows])
            else:rows=pub.batch(out,cfg)
        self.assertEqual([r['requiresPlayer'] for r in rows],list(cfg['packs'].values()))
        self.assertEqual(len({r['id'] for r in rows}),len(rows))
        prior=json.loads((pub.ROOT/'1989roto/web/src/mod-releases.json').read_bytes())
        # On the release-request commit Pages still has the old rows; after the
        # website ships, a row at this exact immutable URL must already match.
        by_file={r['file']:r for r in prior}
        for r in rows:
            if r['file'] in by_file:
                mirrored=by_file[r['file']]
                self.assertTrue(set(r['legacy']).issubset(mirrored['legacy']))
                self.assertEqual(mirrored,r|{'legacy':mirrored['legacy']})
        pub.cumulative(prior,[r for r in rows if r['file'] not in by_file])
        old=credits_input(pub.HERE.parent/'ci/fixtures/public-26.17'/pub.CREDITS_NAME,issued=True)
        if pub.CREDITS_NAME in cfg['packs']:
            new=rows[list(cfg['packs']).index(pub.CREDITS_NAME)]
            self.assertEqual(new['bundleId'],old['bundle']);self.assertGreater(pub.version(new['version']),pub.version(old['version']))
            self.assertNotEqual(new['sha256'],old['sha256'])

    def test_no_downgrade_retag_or_replacement_by_a_different_family(self):
        old=dict(id='buffer.one',bundleId='a',version='1.9',legacy=['abc'])
        other=dict(id='buffer.two',bundleId='b',version='1.0',legacy=[])
        new=old|dict(version='1.10',legacy=[])
        self.assertEqual(pub.cumulative([old,other],[new]),[new|dict(legacy=['abc']),other])
        for pack in (old,old|dict(version='1.9.0'),old|dict(version='1.2'),new|dict(bundleId='b'),new|dict(id='buffer.three')):
            with self.assertRaises(ValueError):pub.cumulative([old,other],[pack])
        with self.assertRaises(ValueError):pub.cumulative([old,old],[])
        with self.assertRaises(ValueError):pub.cumulative([],[old,old])

    def test_public_asset_is_exact_stable_origin_and_uploaded(self):
        name='Mod.roto';tag='roto-mods-26.18';url=f'https://github.com/{pub.REPO}/releases/download/{tag}/{name}'
        a=dict(name=name,browser_download_url=url,state='uploaded',digest='sha256:'+'c'*64)
        rel=dict(tag_name=tag,draft=False,prerelease=False,assets=[a]);self.assertEqual(pub.asset(rel,tag,name),a)
        for bad in (dict(tag_name='main'),dict(draft=True),dict(prerelease=True),dict(assets=[a|dict(browser_download_url=url+'?raw=true')]),dict(assets=[a|dict(state='new')]),dict(assets=[a,a])):
            with self.assertRaises(ValueError):pub.asset(rel|bad,tag,name)

    def test_selection_binds_android_readback_and_retained_off_state(self):
        r=dict(id='buffer.no-start-credits',version='1.1',bundleId=pub.CREDITS_FAMILY)
        s=dict(source='c'*40,apk='d'*64,rows=[r]);obs=[[r['id'],r['bundleId'],r['version']]]
        result=dict(mode='files',selection=s,observed=obs,selectedTogether=1,retainedOff=True)
        with patch.object(pub,'spec',return_value={'packs':{pub.CREDITS_NAME:'26.18'}}):
            pub.check_imports(result,s)
            for bad in (dict(mode='live'),dict(selection=s|dict(apk='e'*64)),dict(observed=[]),dict(selectedTogether=0),dict(retainedOff=False)):
                with self.assertRaises(ValueError):pub.check_imports(result|bad,s)


if __name__=='__main__':unittest.main()
