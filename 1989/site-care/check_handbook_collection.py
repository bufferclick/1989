"""Restore every published project and compile it using only the downloadable text."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]


def check(text):
    tool,=re.findall(r'^BEGIN RESTORE TOOL: restore_project\.py\n(.*?)^END RESTORE TOOL$',text,re.M|re.S)
    source=ROOT/'1989roto/web/src';rows=json.loads((source/'mod-releases.json').read_bytes())+json.loads((source/'collection.json').read_bytes())
    volume=json.loads((ROOT/'1989roto/web/handbook/source-volume.json').read_bytes());folders={}
    for f in next(g['files'] for g in volume['groups'] if g['key']=='authored-projects'):
        if not f['path'].endswith('/roto.json'): continue
        m=json.loads(f['body']);folders[m['id'],m['version']]=f['path'].split('/')[2]
    # Delisting affects discovery, not the offline source-volume contract.
    current=len(rows)
    for old in json.loads((source/'unlisted.json').read_bytes()):
        version,=[v for (family,v),slug in folders.items() if family==old['id'] and slug==old['slug']]
        rows.append(dict(old,version=version))
    with tempfile.TemporaryDirectory() as t:
        d=Path(t);(d/'book.txt').write_bytes(text.encode());(d/'restore_project.py').write_text(tool);exact=0
        def run(*args,ok=True):
            r=subprocess.run([sys.executable,'-I','-S',*args],cwd=d,capture_output=True,text=True,timeout=8)
            assert (r.returncode==0)==ok,r.stderr
        for r in rows:
            slug=folders[r['id'],r['version']];name=r.get('filename') or r['file'].rsplit('/',1)[-1]
            run('restore_project.py','book.txt',slug,slug);run(slug+'/compiler.py',slug+'/mod',name)
            history={('buffer.no-start-credits','1.1'):'public-26.19',('buffer.better-controls','1.0'):'public-26.22'}
            folder=history.get((r['id'],r['version']));official=(ROOT/'1989/mod-studio/ci/fixtures'/folder if folder else ROOT/'1989/mods')/name
            assert hashlib.sha256(official.read_bytes()).hexdigest()==r['sha256']
            with zipfile.ZipFile(d/name) as z,zipfile.ZipFile(official) as ref:
                assert z.comment==ref.comment and z.namelist()==ref.namelist() and all(z.read(n)==ref.read(n) for n in z.namelist())
            exact+=int((d/name).read_bytes()==official.read_bytes())
        run('restore_project.py','book.txt','../outside','no',ok=False)
        # A stale/mangled image must not leave a partial project on disk.
        image=next(a['base64'] for a in volume['art'] if '/classic-wake/' in a['path'])
        (d/'bad.txt').write_text(text.replace(image,'A'+image[1:]));run('restore_project.py','bad.txt','classic-wake','no',ok=False);assert not (d/'no').exists()
    print(f'TXT alone restored {current} published and {len(rows)-current} historical projects (including binary icons); {exact} byte-identical ZIPs on this toolchain, all entries and bundle IDs matched.')


if __name__=='__main__':check(Path(sys.argv[1]).read_text())
