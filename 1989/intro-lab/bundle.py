"""Build bounded, input-relative scene edits. Keep every untouched UnityFS block compressed."""
import base64,io,struct
import lz4.block
from markers import make_markers
from recipe import directory,expand,sha,b64,require,cstr,fields
from scene import apply_edits


def pack_reservation(blocks):
    """Don't repeat hundreds of KiB of base64 zeroes in every signed-layout recipe."""
    import base64,zlib
    for r in blocks:
        for e in r['edits']:
            if len(e[2])<65536:continue
            data=base64.b64decode(e[2]);packed=zlib.compress(data,9)
            if len(packed)<len(data)//2:e[2:]=[b64(packed),len(data)]


def plan(raw, bank_ops, *, presentation=False):
    _,_,rows,banks=directory(raw); edits=[]; growth={}
    for name,ops in bank_ops.items():
        off,n=banks[name]; growth[name]=sum(len(b)-remove for _,remove,b in ops)
        for at,remove,b in ops:
            require(0<=at<=at+remove<=n, 'Edit outside bank'); edits.append((off+at,remove,b))
    edits.sort(); blocks=[]
    for pos,at,n,c,bits in rows:
        selected=[]
        while edits and edits[0][0]<pos+n:
            p,d,b=edits.pop(0);require(p>=pos,'Overlapping edits');r=min(d,pos+n-p);selected.append((p-pos,r,b))
            if d>r:edits.insert(0,(p+r,d-r,b''))
        if not selected:continue
        data=expand(raw[at:at+c],bits&63,n);out=apply_edits(data,selected)
        require(0<len(out)<(5120 if presentation else 256)*1024, 'Composed block outside budget')
        blocks.append(dict(pos=pos,sourceAt=at,layout=[n,c,bits],before=sha(data),after=sha(out),size=len(out),edits=[[p,r,b64(s)] for p,r,s in selected]))
    require(not edits and sum(growth.values())==sum(r['size']-r['layout'][0] for r in blocks), 'Missing scene edits')
    return blocks,growth


def header(original, blocks, growth, *, partial=False):
    size_at,tab,rows,banks=directory(original,full=not partial)
    # Key by bank-relative position even when an earlier, independently edited menu grew.
    indexed={r['pos']:r for r in blocks};table=bytearray(tab);size=0
    for i,(pos,_,n,c,bits) in enumerate(rows):
        if pos in indexed:
            b=indexed.pop(pos);require(b['layout']==[n,c,bits],'Incompatible scene blocks');n=c=b['size'];struct.pack_into('>IIH',table,20+10*i,n,c,bits&~63)
        size+=c
    require(not indexed,'Missing source block');f=io.BytesIO(tab);f.seek(20+len(rows)*10)
    for _ in range(fields(f,'>I')[0]):
        p=f.tell();a,n,_=fields(f,'>QQI');name=cstr(f,512);offset=sum(delta for k,delta in growth.items() if banks[k][0]+banks[k][1]<=a)
        struct.pack_into('>QQ',table,p,a+offset,n+growth.get(name,0))
    # One contiguous sign-time mesh reservation can span several ordinary stored
    # UnityFS blocks. The emitted data bytes are already contiguous. Only the front
    # directory needs extra descriptors. Never inflate unrelated source blocks.
    records=[]
    for i in range(len(rows)):
        record=table[20+i*10:30+i*10];n,c,bits=struct.unpack('>IIH',record)
        if n<=256*1024:records.append(record);continue
        require(n==c and not bits&63 and n<5120*1024,'Unexpected large non-stored block')
        for a in range(0,n,128*1024):
            step=min(128*1024,n-a);records.append(struct.pack('>IIH',step,step,bits))
    table=table[:16]+struct.pack('>I',len(records))+b''.join(records)+table[20+10*len(rows):]
    packed=lz4.block.compress(bytes(table),store_size=False,mode='high_compression');h=bytearray(original[:size_at]+bytes(20));h+=bytes(-len(h)%16)+packed;h+=bytes(-len(h)%16);struct.pack_into('>QIII',h,size_at,len(h)+size,len(packed),len(table),0x243);return bytes(h)


def trial_bundle(z,raw,_wake,observer_only=False,paced=True,catchup=2,light_bed=True):
    ops=make_markers(z,raw,diagnostics=True,observer_only=observer_only,paced=paced,catchup=catchup,light_bed=light_bed);blocks,growth=plan(raw,ops);by={b['sourceAt']:b for b in blocks};out=io.BytesIO();out.write(header(raw,blocks,growth))
    for _,at,n,c,bits in directory(raw)[2]:
        data=raw[at:at+c];b=by.get(at)
        if b:
            data=apply_edits(expand(data,bits&63,n),[(p,k,base64.b64decode(v)) for p,k,v in b['edits']]);require(sha(data)==b['after'],'Intro block mismatch')
        out.write(data)
    return out.getvalue()

if __name__=='__main__':
    from trial import make
    import sys
    from pathlib import Path
    from functools import partial
    make(Path(sys.argv[1]),Path(sys.argv[2]),partial(trial_bundle,observer_only='--observe-stock' in sys.argv[3:],paced='--legacy-steps' not in sys.argv[3:],catchup=3 if '--previous-budget' in sys.argv[3:] else 2,light_bed='--full-bed-camera' not in sys.argv[3:]))
