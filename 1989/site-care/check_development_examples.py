"""Rebuild the three *unreleased* pack examples from TXT files with no checkout
or third-party packages in the compiler process. Distinct from playing Practice
on the public Android player or observing the stock renderer in a device test.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

PACKS={
    'TEXTURES':('textures','actors/granny-visual','1.0',{'profile':'living-granny'}),
    'No-Start-Credits':('no-start-credits','start/credits','1.1',{'skip':True,'presentation':'loading-until-title'}),
    'Better-Controls':('better-controls','controls/editor','1.0',{'editor':'better-controls'}),
}


def check(text):
    blocks=re.findall(r'^BEGIN LAB FILE: ([^\n]+)\n(.*?)^END LAB FILE$',text,re.S|re.M)
    expected={'worker/compiler.py','worker/projects.py'}
    for name,(slug,effect,*_) in PACKS.items():
        expected.update([name+'.1989project',f'mods-src/{slug}/roto.json',f'mods-src/{slug}/overlay/{effect}.json'])
    assert len(blocks)==len(expected) and {p for p,_ in blocks}==expected
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);worker='worker/compiler.py'
        for path,body in blocks:
            f=d/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(body.encode())
        builds={}
        for name,(slug,selector,version,value) in PACKS.items():
            project=name+'.1989project';f=name+'.roto';path='overlay/'+selector+'.json'
            # Keep only this named script directory, Python standard library and
            # copied sibling worker; no PYTHONPATH, site packages, home or repo.
            subprocess.run([sys.executable,'-E','-s','-S',worker,'--project',project,f],cwd=d,check=True,timeout=7,capture_output=True)
            data=(d/f).read_bytes();digest=hashlib.sha256(data).hexdigest();assert digest in text and f'Expected {len(data)} bytes' in text
            with zipfile.ZipFile(d/f) as z:
                assert z.namelist()==['manifest.json',path] and json.loads(z.read(path))==value
                meta=json.loads(z.read('manifest.json'));assert meta['version']==version
                assert meta['files']==[dict(bytes=len(z.read(path)),path=path,sha256=hashlib.sha256(z.read(path)).hexdigest())]
                assert z.read(path)==(d/'mods-src'/slug/path).read_bytes() and z.comment.decode()=='1989.bundle/1:'+json.loads((d/project).read_bytes())['bundleUuid']
            builds[name]=digest
        # A custom model URI is NOT part of the declarative effect. The same
        # copied worker must refuse this rather than packaging an inert file.
        folder=d/'mods-src/textures/overlay/actors';(folder/'granny-visual.json').write_text('{"profile":"living-granny","file":"skin.glb"}')
        bad=subprocess.run([sys.executable,'-E','-s','-S',worker,'--project','TEXTURES.1989project','Bad.roto'],cwd=d,capture_output=True,timeout=7)
        assert bad.returncode and not (d/'Bad.roto').exists()
    print('TXT-only working packs (not an installed game):',json.dumps(builds,sort_keys=True))

if __name__=='__main__':check(Path(sys.argv[1]).read_text(encoding='utf-8'))
