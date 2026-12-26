"""Package just the reviewed manager, Windows compiler and public mod sources; never a game or key."""
import argparse,hashlib,json,os,tempfile,zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];ROTO=ROOT/'1989roto';PROOF=ROOT/'1989/checks/results/mod-studio/v2'

def sha(b):return hashlib.sha256(b).hexdigest()
def pack(manager,exe,out):
    android=json.loads((PROOF/'record.json').read_text());windows=json.loads((PROOF/'compiler-provenance.json').read_text());name='1989-Mod-Studio.apk';pack='Buffers-Speedrun.roto'
    entries={name:Path(manager).read_bytes(),'roto-mod-compiler.exe':Path(exe).read_bytes(),pack:(HERE/'app/src/main/assets'/pack).read_bytes(),'Legacy-Granny.roto':(ROOT/'1989/mods/Legacy-Granny.roto').read_bytes(),'START-HERE.txt':(HERE/'START-HERE.txt').read_bytes()}
    if android['manager']['package']!='app.buffer.n1989.modstudio' or not android['stockStillExact'] or any(sha(entries[k])!=android['sha256'][k] for k in (name,pack,'Legacy-Granny.roto')) or sha(entries['roto-mod-compiler.exe'])!=windows['sha256']['roto-mod-compiler.exe']:raise ValueError('Not the verified release files.')
    for k in ('Ai knowledge.readme','Speedrun.1989project','mods-src/buffers-speedrun/roto.json','mods-src/buffers-speedrun/overlay/player/wake.json','mods-src/buffers-speedrun/overlay/app/export.json','mods-src/buffers-speedrun/overlay/app/icon.png'):entries['Author/'+k]=(ROTO/k).read_bytes()
    entries['SHA256SUMS.txt']=''.join(f'{sha(b)}  {k}\n' for k,b in sorted(entries.items())).encode()
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=out.parent,delete=False) as f:temp=Path(f.name)
    try:
        with zipfile.ZipFile(temp,'w',allowZip64=False) as z:
            for k,b in entries.items():
                i=zipfile.ZipInfo(k,(1989,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
        with zipfile.ZipFile(temp) as z:
            if len(z.namelist())!=len(entries) or any(z.read(k)!=b for k,b in entries.items()):raise ValueError('Kit readback failed.')
        if out.exists():
            if sha(out.read_bytes())!=sha(temp.read_bytes()):raise ValueError('Will not replace an existing different kit.')
        else:os.link(temp,out)
    finally:temp.unlink(missing_ok=True)
    return sha(out.read_bytes())
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manager');p.add_argument('exe');p.add_argument('output');a=p.parse_args();print(pack(a.manager,a.exe,a.output),a.output)
