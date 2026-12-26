"""Package ONLY the pinned, already device-tested lab APKs (from the unpacked CI artifact).
Usage: python3 1989/checks/build_picker_kit.py <unpacked-artifact-dir> <new-kit.zip>
"""
import argparse
import hashlib
from pathlib import Path
import json
import zipfile

HERE=Path(__file__).resolve().parent
RECORD=HERE/'results/picker-lab/v1'

def make(batch,out):
    record=json.loads((RECORD/'provenance.json').read_text());items={}
    for name in ('1989-File-Desk.apk','Lantern-Room.apk','Lantern-Shift.roto'):
        f=batch/name
        if not 0<f.stat().st_size<6*1024**2:raise ValueError(f'Unexpected input size: {name}')
        b=f.read_bytes()
        if hashlib.sha256(b).hexdigest()!=record['sha256'][name]:raise ValueError(f'Not the device-tested bytes: {name}')
        items[name]=b
    for n in ('Lantern-Fall.wav','Lantern-Rise.wav'):items['Audio-controls/'+n]=(HERE/'chase-audio'/n).read_bytes()
    items['START-HERE.txt']=(RECORD/'START-HERE.txt').read_bytes()
    items['SHA256SUMS.txt']=''.join(f'{hashlib.sha256(b).hexdigest()}  {n}\n' for n,b in items.items()).encode()
    with zipfile.ZipFile(out,'x') as z:
        for n,b in items.items():
            i=zipfile.ZipInfo(n,(1989,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('artifact',type=Path);p.add_argument('new_file',type=Path);a=p.parse_args();make(a.artifact,a.new_file)
