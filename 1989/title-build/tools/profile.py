"""Compile a small, data-only, input-relative layout recipe. Only for one pinned APK.
The Android builder copies the caller's archive and expands just the blocks housing level0.
"""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import lz4.block
from scene import make, require, one, align, apply_edits
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'stock-lab'))
from plain_scenes import cstr, fields, exact, expand
from public_assets import stock_zip, STOCK

ASSET='assets/bin/Data/data.unity3d'
OLD='com.OmegaMegaGigalIntel.GrannyLegacy'; NEW='app.buffer.n1989.grannylegacy.custom'
def b64(b): return base64.b64encode(b).decode()
def make_profile(apk):
    with stock_zip(apk) as z:
        data=z.read(ASSET); renames={}
        for name in ('AndroidManifest.xml','resources.arsc'):
            b=z.read(name); ops=[]
            for old,new in ((OLD,NEW),('Granny: Legacy','1989: Subtitle')):
                for enc in ('utf-8','utf-16-le'):
                    a=old.encode(enc); p=0
                    while (p:=b.find(a,p))!=-1:
                        ops.append([p,b64(a),b64(new.encode(enc))]);p+=len(a)
            require(any(base64.b64decode(o[1]).replace(b'\0',b'')==OLD.encode() for o in ops), 'No old package name in '+name)
            renames[name]=ops
    f=io.BytesIO(data); require(cstr(f,16)=='UnityFS' and fields(f,'>I')==(8,), 'Unsupported data container'); cstr(f,64)
    require(cstr(f,64)=='2022.3.62f2', 'Unsupported Unity revision'); sizeat=f.tell(); size,packed,raw,flags=fields(f,'>QIII')
    require(size==len(data) and flags==0x243, 'Only the pinned plain front-directory bundle is supported')
    f.seek(align(f.tell(),16)); toc=io.BytesIO(expand(exact(f,packed),flags&63,raw)); first=align(f.tell(),16)
    require(exact(toc,16)==bytes(16), 'Not the expected ordinary zero-hash UnityFS directory'); n,=fields(toc,'>I')
    blocks=[fields(toc,'>IIH') for _ in range(n)]; n,=fields(toc,'>I'); dirs=[]
    for _ in range(n): dirs.append((*fields(toc,'>QQI'), cstr(toc,512)))
    require(toc.tell()==raw and sum(b[1] for b in blocks)==len(data)-first, 'Unrecognized container extent')
    off,length,_,_=one((d for d in dirs if d[3]=='level0'), 'Missing title scene')
    pos=0; phys=first; hit=[]; expanded=bytearray()
    for i,(u,c,flag) in enumerate(blocks):
        if pos<off+length and pos+u>off:
            if not hit: begin=phys; virtual=pos
            require(flag&~0x43==0 and flag&3 in (0,2,3), 'Unsupported scene compression')
            hit.append(i); expanded+=expand(data[phys:phys+c],flag&3,u)
        pos+=u; phys+=c
    require(0<len(expanded)<32*1024**2 and hit==list(range(hit[0],hit[-1]+1)), 'Scene working set out of bounds')
    prefix=off-virtual; bank=bytes(expanded[prefix:prefix+length]); edits,slot,newlen=make(bank); delta=newlen-length
    for k in ('lengthAt','sizeAt','objectEnd'): slot[k]+=prefix
    edits=[(prefix+p,q,v) for p,q,v in edits]; newsize=len(expanded)+delta
    # Only the edited block window is stored plain; the remaining compressed blocks are copied verbatim.
    plain=[(min(131072,newsize-p),)*2+(0,) for p in range(0,newsize,131072)]
    updated=blocks[:hit[0]]+plain+blocks[hit[-1]+1:]; tab=bytearray(bytes(16)+struct.pack('>I',len(updated)))
    for b in updated: tab+=struct.pack('>IIH',*b)
    tab+=struct.pack('>I',len(dirs))
    for a,b,k,name in dirs:
        if name=='level0': b+=delta
        elif a>=off+length: a+=delta
        else: require(a+b<=off,'Another named asset overlaps level0')
        tab+=struct.pack('>QQI',a,b,k)+name.encode()+b'\0'
    packedtab=lz4.block.compress(bytes(tab),store_size=False,mode='high_compression'); header=bytearray(data[:sizeat]+bytes(20));header+=bytes(-len(header)%16)+packedtab;header+=bytes(-len(header)%16)
    struct.pack_into('>QIII',header,sizeat,len(header)+sum(b[1] for b in updated),len(packedtab),len(tab),flags)
    return dict(schema=1, stock=STOCK, renames=renames, asset=ASSET, sourceBytes=len(data), header=b64(header), skip=first, keep=begin-first,
                blocks=[blocks[i] for i in hit], rawBytes=len(expanded), newBytes=newsize, rawSha256=hashlib.sha256(expanded).hexdigest(),
                edits=[[p,q,b64(v)] for p,q,v in edits], slot=slot)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('apk',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
    profile=make_profile(a.apk);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(profile,separators=(',',':'))+'\n');print('Recipe:',a.output.stat().st_size,'bytes; scene window:',profile['rawBytes'],'->',profile['newBytes'])
