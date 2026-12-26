"""Release metadata failures are a hard stop, not a reason to drop a download."""
import subprocess
import unittest
from unittest.mock import patch

from check_downloads import release_metadata, targets, ROOT

class CandidateDownloads(unittest.TestCase):
    def test_missing_editions_name_every_blocked_file(self):
        rows=targets((ROOT/'1989roto/web/src/downloads.js').read_text())
        missing=subprocess.CompletedProcess([],1,'','gh: Not Found (HTTP 404)')
        with patch('subprocess.run',return_value=missing) as get:
            with self.assertRaises(ValueError) as error:release_metadata(rows)
        self.assertEqual(get.call_count,len(set(tag for _,tag,_ in rows)))
        self.assertIn('site publication blocked',str(error.exception))
        for _,tag,name in rows:
            self.assertIn(tag+' (HTTP 404)',str(error.exception));self.assertIn(name,str(error.exception))

    def test_compatible_packs_and_stable_player_are_independent(self):
        text=(ROOT/'1989roto/web/src/downloads.js').read_text()
        import re
        edition=re.search(r"playerEdition = '(\d+\.\d+)'",text)[1]
        rows=targets(text)
        self.assertIn(('selector','roto-compiler-26.15','Granny-Spawn-Selector.roto'),rows)
        self.assertIn(('player','1989-player-v'+edition,'1989.apk'),rows)
        if any(k=='textures' for k,_,_ in rows):
            self.assertIn(('legacyCredits','roto-compiler-26.15','No-Start-Credits.roto'),rows)
            for key,file in [('credits','No-Start-Credits'),('controls','Better-Controls'),('textures','TEXTURES')]:
                self.assertIn((key,'roto-mods-26.18',file+'.roto'),rows)
            with self.assertRaises(ValueError):targets(text.replace("  credits: releases + 'roto-mods-26.18/", "  credits: releases + 'roto-compiler-26.15/"))
        if any(k=='optimized' for k,_,_ in rows):
            self.assertIn(('optimized','roto-mods-26.17','GrannyOptimized.roto'),rows)
            with self.assertRaises(ValueError):targets(text.replace("  optimized: releases + 'roto-mods-", "  optimized: releases + 'roto-compiler-"))
        with self.assertRaises(ValueError):targets(text.replace('/guide/1989-guide.txt','/guide/ai/author-prompt.txt'))
        with self.assertRaises(ValueError):targets(text.replace('1989-player-v'+edition+'/', '1989-player-preview-v'+edition+'/'))
        with self.assertRaises(ValueError):targets(text.replace("Granny-Spawn-Selector.roto',", "wrong.roto',"))

    def test_editor_maintenance_does_not_reissue_old_mods(self):
        text=(ROOT/'1989roto/web/src/downloads.js').read_text()
        rows=targets(text)
        self.assertIn(('compiler','roto-compiler-26.16','roto-mod-compiler.exe'),rows)
        with self.assertRaises(ValueError):targets(text.replace('26.15/Fast-Intro.roto','26.16/Fast-Intro.roto'))

    def test_published_credits_does_not_follow_the_working_revision(self):
        import hashlib,json,zipfile
        from check_downloads import published_pack
        tag='roto-compiler-26.15'; name='No-Start-Credits.roto'; public=published_pack(tag,name); working=ROOT/'1989/mods'/name
        release=json.loads((ROOT/'1989/checks/results/compiler/26.15/release.json').read_bytes())['assets'][name]
        self.assertEqual('sha256:'+hashlib.sha256(public.read_bytes()).hexdigest(),release['digest'])
        self.assertEqual(public.stat().st_size,release['size'])
        with zipfile.ZipFile(public) as old,zipfile.ZipFile(working) as new:
            self.assertEqual(old.comment,new.comment)
            self.assertEqual(json.loads(old.read('manifest.json'))['version'],'1.0')
            self.assertNotEqual(old.read('manifest.json'),new.read('manifest.json'))

    def test_single_failed_tag_is_not_a_partial_success(self):
        rows=[('player','1989-player-v26.13','1989.apk'),('intro','roto-compiler-26.13','Fast-Intro.roto')]
        ready=subprocess.CompletedProcess([],0,'{"tag_name":"1989-player-v26.13"}','')
        denied=subprocess.CompletedProcess([],1,'','gh: access denied (HTTP 403)')
        with patch('subprocess.run',side_effect=[ready,denied]):
            with self.assertRaisesRegex(ValueError,r'roto-compiler-26\.13 \(HTTP 403\)'):release_metadata(rows)

if __name__=='__main__':unittest.main()
