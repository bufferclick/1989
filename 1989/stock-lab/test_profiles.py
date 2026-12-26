import json
import tempfile
import unittest
from pathlib import Path
import zipfile
from stick_pack import ENTRY,HERE,build,coordinates,profile

class PackTests(unittest.TestCase):
    def test_both_exact_packs_rebuild(self):
        with tempfile.TemporaryDirectory() as d:
            for stem,art,pid,title,point in [('left-middle','Left-Middle','buffer.stick-left','Left Middle',[397,441]),('low-middle','Low-Middle','buffer.stick-low','Low Middle',[537,527])]:
                expected=HERE/'packs'/(art+'.roto');new=Path(d)/expected.name
                result=build(HERE/'profiles'/(stem+'.json'),new,pid,title+' · Stock HUD Lab')
                self.assertEqual(expected.read_bytes(),new.read_bytes());self.assertEqual(result['tap'],point)
                with self.assertRaises(ValueError):build(HERE/'profiles'/(stem+'.json'),new,pid,title)
    def test_invalid_profiles(self):
        spec={'type':'stock-lab/stick-tap-v1','reference':[1440,720],'tap':[397,441]}
        for k,v in [('type','command'),('tap',[397,True]),('tap',[0,0]),('tap',[397.0,441]),('more',1)]:
            with self.assertRaises(ValueError):coordinates(json.dumps({**spec,k:v}).encode())
        with self.assertRaises(ValueError):coordinates(b'{"tap":1,"tap":2}')
    def test_declared_payload_and_only_two_members(self):
        with zipfile.ZipFile(HERE/'packs/Left-Middle.roto') as z:
            manifest=z.read('manifest.json');raw=z.read(ENTRY)
        with tempfile.TemporaryDirectory() as d:
            bad=Path(d)/'bad.roto'
            for member,data in [('extra.txt',b'other'),(ENTRY,raw.replace(b'397',b'399'))]:
                with zipfile.ZipFile(bad,'w') as z:
                    z.writestr('manifest.json',manifest)
                    if member!=ENTRY:z.writestr(ENTRY,raw)
                    z.writestr(member,data)
                with self.assertRaises(ValueError):profile(bad)
