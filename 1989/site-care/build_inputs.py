"""Materialize only the four known public build inputs on a clean CI checkout.
Never overwrite an existing modified download. The Windows tool doesn't ship these binaries.
"""
import base64
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / '1989roto'
NAMES = ('updates/latest.json', 'downloads/Legacy-Granny.roto', 'downloads/roto-mod-compiler.exe', 'downloads/1989.26.6.apk')

def materialize():
    inventory = json.loads((HERE / 'inventory.json').read_text())
    for name in NAMES:
        file = ROOT / name; oid = inventory['files'][name]
        if file.exists(): data = file.read_bytes()
        else:
            obj = json.loads(subprocess.check_output(['gh','api',f'repos/bufferclick/1989roto/git/blobs/{oid}'],timeout=90))
            assert obj['sha']==oid and obj['encoding']=='base64' and obj['size']<=10<<20
            data = base64.b64decode(obj['content']); assert len(data)==obj['size']
        assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==oid, name
        if not file.exists(): file.parent.mkdir(parents=True, exist_ok=True); file.write_bytes(data)
        print('Verified existing release input:',name)

if __name__=='__main__': materialize()
