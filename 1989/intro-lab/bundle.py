"""Build bounded, input-relative scene edits. Keep every untouched UnityFS block compressed."""
import base64,io,struct
import lz4.block
from markers import make_markers
from recipe import directory,expand,sha,b64,require,cstr,fields
from scene import apply_edits


def plan(raw, bank_ops):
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
        require(0<len(out)<256*1024, 'Intro block outside budget')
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
    packed=lz4.block.compress(bytes(table),store_size=False,mode='high_compression');h=bytearray(original[:size_at]+bytes(20));h+=bytes(-len(h)%16)+packed;h+=bytes(-len(h)%16);struct.pack_into('>QIII',h,size_at,len(h)+size,len(packed),len(table),0x243);return bytes(h)


def trial_bundle(z,raw,_wake,observer_only=False,paced=True):
    ops=make_markers(z,raw,diagnostics=True,observer_only=observer_only,paced=paced);blocks,growth=plan(raw,ops);by={b['sourceAt']:b for b in blocks};out=io.BytesIO();out.write(header(raw,blocks,growth))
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
    make(Path(sys.argv[1]),Path(sys.argv[2]),partial(trial_bundle,observer_only='--observe-stock' in sys.argv[3:],paced='--legacy-steps' not in sys.argv[3:]))
