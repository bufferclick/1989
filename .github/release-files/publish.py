"""One-shot, checksummed release handoff: no binaries tracked in the app tree and no preview links."""
from pathlib import Path
from zipfile import ZipFile
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile

TAG = 'roto-v26.4'
REPO = 'bufferclick/1989'
ZIP = '1989roto-26.4.zip'
BASE = Path(__file__).parent / TAG
MEMBERS = {
    'downloads.html':'downloads.html', '1989roto-preview.png':'docs/downloads.png',
    'publisher.html':'publisher.html', 'publisher.html.txt':'publisher.html',
    '1989-publisher-android-arm64.zip':'1989-publisher-android-arm64.zip',
    '1989-transparent.png':'art/1989-transparent.png', '1989-transparent.svg':'art/1989-transparent.svg',
    'START-HERE.txt':'publisher/START-HERE.txt', 'database.rules.json':'database.rules.json',
    'roto-mod-compiler.exe':'roto-mod-compiler.exe', 'roto-mod-instructions.readme':'roto-mod-instructions.readme',
    'field-clock.roto':'field-clock.roto', 'FIREBASE.md':'ops/FIREBASE.md', 'ROTO-README.md':'README.md',
}

def gh(*args):
    return subprocess.check_output(['gh', *map(str,args)])

def release():
    info=json.loads(gh('api',f'repos/{REPO}/releases/492954802'))
    if info['tag_name']!=TAG: raise ValueError('Unexpected release')
    return info

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    if os.environ.get('GITHUB_REPOSITORY')!=REPO: raise ValueError('Unexpected repository')
    expected={}
    for line in (BASE/'SHA256SUMS.txt').read_text().splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})  ([-a-zA-Z0-9.]+)',line)
        if not m or m[2] in expected: raise ValueError('Invalid release manifest')
        expected[m[2]]=m[1]
    if set(expected)!={ZIP,*MEMBERS}: raise ValueError('Asset manifest mismatch')
    expected['SHA256SUMS.txt']=digest(BASE/'SHA256SUMS.txt')
    obj=(BASE/'input-blob.txt').read_text().strip()
    if not re.fullmatch('[a-f0-9]{40}',obj): raise ValueError('Invalid transfer object')
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp); entry=json.loads(gh('api',f'repos/{REPO}/git/blobs/{obj}'))
        if entry.get('sha')!=obj or entry.get('encoding')!='base64' or not 0<entry['size']<=16*1024**2: raise ValueError('Unexpected input blob')
        (out/ZIP).write_bytes(base64.b64decode(entry['content']))
        if digest(out/ZIP)!=expected[ZIP]: raise ValueError('Wrong input ZIP')
        with ZipFile(out/ZIP) as z:
            for dest,member in MEMBERS.items():
                if sum(n==member for n in z.namelist())!=1 or z.getinfo(member).file_size>16*1024**2:raise ValueError('Invalid ZIP member')
                (out/dest).write_bytes(z.read(member))
        shutil.copyfile(BASE/'SHA256SUMS.txt',out/'SHA256SUMS.txt')
        info=release(); by_name={a['name']:a for a in info['assets']}; missing=[]
        for name,want in expected.items():
            p=out/name
            if digest(p)!=want:raise ValueError('Local checksum mismatch: '+name)
            old=by_name.get(name)
            if old is None:missing.append(str(p));continue
            if old['state']!='uploaded' or old.get('digest')!='sha256:'+want or old['size']!=p.stat().st_size:raise ValueError('Not replacing a conflicting upload: '+name)
        if missing:
            if not info['draft']:raise ValueError('Not modifying an already published release')
            gh('release','upload',TAG,'--repo',REPO,*missing)
        info=release(); by_name={a['name']:a for a in info['assets']}
        for name,want in expected.items():
            a=by_name.get(name,{})
            if a.get('state')!='uploaded' or a.get('digest')!='sha256:'+want or a.get('size')!=(out/name).stat().st_size:raise ValueError('Hosted checksum mismatch: '+name)
        if info['draft']:
            gh('release','edit',TAG,'--repo',REPO,'--draft=false','--latest=false','--notes-file',BASE/'notes.md')
        if release()['draft']:raise ValueError('Release still in draft')
        downloaded=out/'verified'
        gh('release','download',TAG,'--repo',REPO,'--dir',downloaded)
        if not all(digest(downloaded/n)==h for n,h in expected.items()):raise ValueError('Downloaded asset mismatch')
        print(f'Published and re-downloaded {len(expected)} verified assets: https://github.com/{REPO}/releases/tag/{TAG}')

if __name__=='__main__':main()
