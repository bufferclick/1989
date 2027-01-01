"""Versioned contracts; a historical receipt can't authorize different built-ins."""
import json
from pathlib import Path
import tempfile
import unittest

from feature_evidence import observed
from release import check_room_proof
from release_mods import batch,spec

ROOT=Path(__file__).resolve().parents[3]
RESULTS=ROOT/'1989/checks/results/mod-studio'


class Edition20(unittest.TestCase):
    def test_zero_mod_boot_instead_of_a_disableable_credits_pack(self):
        cold=dict(sampleHz=6,stockMatches=4,signedFrames=25,signedMatches=0)
        b=dict(edition='26.20',unity=cold,withoutStats=cold,builtInWithZeroMods=True,emulatedBatteryC=[31.6,35.7],
               stockPlaylist=[['',2.],['DVloperskylt3',2.],['OmGiCredit_GrannyProjects',3.5]],installedPlaylist=[['',.04]],
               installedSplashFlags=[True,True],scores=[dict(stockMatches=3,signedPeak=.42)]*2)
        observed('boot-check',b)
        for changes in (dict(builtInWithZeroMods=False),dict(installedPlaylist=b['stockPlaylist']),dict(withoutStats=cold|dict(signedMatches=1))):
            with self.assertRaises(ValueError):observed('boot-check',b|changes)

    def test_new_mix_checks_its_sound_and_keeps_the_historical_selection(self):
        old=json.loads((RESULTS/'v26.19/new-features.json').read_bytes())['mixed-profiles']['observation']
        d=json.loads((RESULTS.parent/'working-player/post-26.19/observations.json').read_bytes())['checks']['combinedInstallation']['readback']['Mixed visual and controls game']|dict(edition='26.20')
        observed('mixed-profiles',old); observed('mixed-profiles',d)
        for changes in (dict(enabled=old['enabled']),dict(leftOfShop=False),dict(restoredActorAndRun=False),dict(selectedTracks=['chase']),dict(nextSignModesRestored=False)):
            with self.assertRaises(ValueError):observed('mixed-profiles',d|changes)

    def test_landmark_captions_do_not_relabel_historical_selector_proof(self):
        d=json.loads((RESULTS.parent/'working-player/post-26.19/observations.json').read_bytes())['checks']['combinedInstallation']['readback']['Mixed visual and controls game']|dict(edition='26.24')
        v=d|dict(roomMap='mobile-1.3.3/landmarks',rooms=['Granny: Bedroom','Grandpa: Near old house door']);observed('mixed-profiles',v)
        for patch in (dict(rooms=['Granny: Bedroom','Grandpa: Sewer area']),dict(roomMap=None),dict(roomMap='other')):
            with self.assertRaises(ValueError):observed('mixed-profiles',v|patch)
        v.pop('rooms')
        with self.assertRaises(ValueError):observed('mixed-profiles',v)

    def test_disabled_selector_preserves_builtins_not_the_entire_old_stock_bundle(self):
        old=json.loads((RESULTS/'v26.19/release-selector.json').read_bytes());m=json.loads((RESULTS/'v26.19/record.json').read_bytes())['manager'];pack=(ROOT/'1989/mods/Granny-Spawn-Selector.roto').read_bytes()
        check_room_proof(old,m,old['source'],old['run'],pack)
        m=m|dict(versionName='26.20');new=old|dict(playerVersion='26.20')
        with self.assertRaises(ValueError):check_room_proof(new,m,new['source'],new['run'],pack)
        for k,h,end in [('enabled','1',' plus the observer-free selector'),('disabled','2','; no selector')]:
            new[k]=new[k]|dict(banks=16,logicalSha256=h*64,verified='All logical banks match built-in menus and quiet boot'+end)
        check_room_proof(new,m,new['source'],new['run'],pack)
        for changed in (dict(banks=3),dict(logicalSha256='1'*64),dict(verified='Entire installed bundle identical to stock')):
            with self.assertRaises(ValueError):check_room_proof(new|dict(disabled=new['disabled']|changed),m,new['source'],new['run'],pack)

    def test_both_projects_rebuild_the_separate_version_gated_files(self):
        cfg=spec()
        if cfg['player']!='26.20':self.skipTest('Another edition is under review')
        self.assertEqual(cfg['packs'],{'Unlock-All.roto':'26.20','Custom-Music.roto':'26.20'})
        with tempfile.TemporaryDirectory() as t:rows=batch(Path(t),cfg)
        self.assertEqual({r['id'] for r in rows},{'buffer.custom-music','buffer.unlock-all'})
        self.assertTrue(all(r['requiresPlayer']=='26.20' and r['version']=='1.0' for r in rows))
