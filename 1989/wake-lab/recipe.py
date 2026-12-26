"""Compile per-block input-relative timing rules for the three player-in-bed camera clips.
Only Unity's plain legacy curves: scale key times and their derivative tangents together.
Do not change frame rate, global time, event callbacks, script code or any other animation.
"""
import argparse,base64,copy,hashlib,io,json,math,re,struct,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parents[1];sys.path[:0]=[str(HERE/'stock-lab'),str(HERE/'title-build/tools')]
from plain_scenes import cstr,fields,exact,expand,select
from public_assets import stock_zip,STOCK
from scene import align,one,require,read
from profile import ASSET
import lz4.block
from PIL import Image

CAM='PlayerStuff/PlayerInBed/PlayerCamInBed'; BANK='sharedassets1.assets'; CLIPS=('PlayerInBed','PlayerInBed2','PlayerInBed3')
sha=lambda b:hashlib.sha256(b).hexdigest()
b64=lambda b:base64.b64encode(b).decode()

def directory(buf,full=True):
    f=io.BytesIO(buf);require(cstr(f,16)=='UnityFS' and fields(f,'>I')==(8,),'Not the pinned UnityFS format');cstr(f,64);require(cstr(f,64)=='2022.3.62f2','Different revision');sizeat=f.tell();size,c,n,flags=fields(f,'>QIII');require(flags==0x243 and (not full or size==len(buf)),'Not a plain front directory');f.seek(align(f.tell(),16));tab=expand(exact(f,c),flags&63,n);header=align(f.tell(),16);t=io.BytesIO(tab);require(exact(t,16)==bytes(16),'Unexpected directory');rows=[];pos=0;phys=header
    for i in range(fields(t,'>I')[0]):
        u,c,bits=fields(t,'>IIH');rows.append((pos,phys,u,c,bits));pos+=u;phys+=c
    d={}
    for _ in range(fields(t,'>I')[0]):a,b,kind=fields(t,'>QQI');name=cstr(t,512);d[name]=(a,b)
    require(t.tell()==n and phys==size,'Unexpected extents');return sizeat,tab,rows,d

def patched_header(buf,targets,deltaAt=None):
    sizeat,tab,rows,d=directory(buf,full=deltaAt is None);mutable=bytearray(tab);rem={}
    for block in targets:
        at=block['pos'];pos=at if deltaAt is None or at<deltaAt[0] else at+deltaAt[1];rem[pos]=block
    byte_count=0
    for i,(pos,_,u,c,bits) in enumerate(rows):
        if pos in rem:
            r=rem.pop(pos);require([u,c,bits]==r['layout'],'Misaligned animation block');struct.pack_into('>IIH',mutable,20+10*i,u,u,bits&~63);c=u
        byte_count+=c
    require(not rem,'Missing animation blocks');packed=lz4.block.compress(bytes(mutable),store_size=False,mode='high_compression');header=bytearray(buf[:sizeat]+bytes(20));header+=bytes(-len(header)%16)+packed;header+=bytes(-len(header)%16);struct.pack_into('>QIII',header,sizeat,len(header)+byte_count,len(packed),len(tab),0x243);return b64(header)

def transform(vals):
    if isinstance(vals,dict):return {k:transform(v) for k,v in vals.items()}
    require(isinstance(vals,float) and not math.isnan(vals),'Unrecognised slope');return vals*10

def retime(o):
    src=o.get_raw_data();t=o.read_typetree();require(t.get('m_Legacy') and not t['m_Compressed'] and not t['m_Events'] and not any(t.get(k) for k in ('m_CompressedRotationCurves','m_FloatCurves','m_PPtrCurves','m_EulerCurves')),'Unsupported player curve layout');require(o.save_typetree(copy.deepcopy(t))==src,'Legacy clip did not exactly round-trip');last=0;keys=0
    for group in ('m_PositionCurves','m_RotationCurves','m_ScaleCurves'):
        for c in t[group]:
            for k in c['curve']['m_Curve']:
                tm=k['time'];require(math.isfinite(tm) and tm>=0,'Invalid key time');last=max(last,tm);keys+=1;k['time']=tm/10
                for name in ('inSlope','outSlope'):k[name]=transform(k[name])
    new=o.save_typetree(t);require(len(new)==len(src) and len(src)%4==0 and last>1,'Unexpected wake timeline');changes={}
    for pos in range(0,len(src),4):
        old=src[pos:pos+4];after=new[pos:pos+4]
        if old==after:continue
        f,=struct.unpack('<f',old);require(math.isfinite(f),'Unexpected edited float');op=one((op for op,n in [('time',f/10),('slope',f*10)] if struct.pack('<f',n)==after),'Change outside timing/tangent fields');changes[pos]=op
    return src,new,changes,dict(name=t['m_Name'],keys=keys,originalSeconds=round(last,6),newSeconds=round(last/10,6),sampleRate=t['m_SampleRate'])

def make(apk,title,tools):
    with stock_zip(apk) as z:
        buf=z.read(ASSET);badging=subprocess.check_output([tools/'aapt','dump','badging',apk],text=True); paths=set(re.findall(r"^application-icon-\d+:'([^']+)'$",badging,re.M));require(paths,'Missing launcher icon');icons={}
        for path in sorted(paths):
            require(path.startswith('res/') and path.endswith('.png'),'Expected simple PNG launcher resource: '+path)
            with Image.open(io.BytesIO(z.read(path))) as im:icons[path]=list(im.size)
    _,_,rows,d=directory(buf);banks,_=select(buf,re.compile('level1|sharedassets1\\.assets'));sf=read(banks[BANK]);scene=read(banks['level1']);trs={};parent={}
    for o in scene.objects.values():
        if o.type.name in ('Transform','RectTransform'):
            t=o.read();trs[o.path_id]=t.m_GameObject.m_PathID;parent[t.m_GameObject.m_PathID]=t.m_Father.m_PathID
    def path(go):
        parts=[]
        while go is not None and len(parts)<80:parts.append(scene.objects[go].peek_name());go=trs.get(parent.get(go))
        return '/'.join(reversed(parts))
    ids={n:one((o.path_id for o in sf.objects.values() if o.type.name=='AnimationClip' and o.peek_name()==n),n) for n in CLIPS};owners=[]
    for o in scene.objects.values():
        if o.type.name!='Animation':continue
        a=o.read(); matches=[p.m_PathID for p in a.m_Animations if p.m_FileID>0 and scene.externals[p.m_FileID-1].path.split('/')[-1]==BANK and p.m_PathID in ids.values()]
        if matches:owners.append((path(a.m_GameObject.m_PathID),sorted(matches)))
    require(owners==[(CAM,sorted(ids.values()))],'A different camera references these clips');off=d[BANK][0];changes={};reports=[]
    for n,pid in ids.items():
        o=sf.objects[pid];src,new,ops,r=retime(o);reports.append(r)
        for i,op in ops.items():changes[off+o.byte_start+i]=(op,src[i:i+4],new[i:i+4])
    selected=[];left=set(changes)
    for pos,phys,u,c,flag in rows:
        if left and min(left)<pos+u:
            hits=sorted(i for i in left if pos<=i<pos+u);b=expand(buf[phys:phys+c],flag&63,u);w=bytearray(b);ops={'time':[],'slope':[]}
            for i in hits:
                idx=i-pos;op,old,new=changes[i];require(idx%4==0 and idx//4<=65535 and b[idx:idx+4]==old,'Unaligned clip');w[idx:idx+4]=new;ops[op].append(idx//4);left.remove(i)
            selected.append(dict(pos=pos,sourceAt=phys,layout=[u,c,flag],before=sha(b),after=sha(w),**{k:b64(struct.pack('<'+'H'*len(v),*v)) for k,v in ops.items()}))
    require(not left and 1<=len(selected)<=8,'Wake working set not bounded');index=one((i for i,b in enumerate(rows) if b[1]==title['skip']+title['keep']),'Title window');boundary=rows[index][0]+title['rawBytes'];delta=title['newBytes']-title['rawBytes']
    require(all(b['pos']>=boundary for b in selected),'Overlapping wake/title windows')
    return dict(schema=1,stock=STOCK,owner=CAM,clips=reports,icons=icons,onlyWakeHeader=patched_header(buf,selected),bothHeader=patched_header(base64.b64decode(title['header']),selected,(boundary,delta)),blocks=selected)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('apk',type=Path);p.add_argument('title',type=Path);p.add_argument('tools',type=Path);p.add_argument('out',type=Path);a=p.parse_args();r=make(a.apk,json.loads(a.title.read_text()),a.tools);a.out.write_text(json.dumps(r,separators=(',',':'))+'\n');print(r['clips'],r['icons'],len(r['blocks']),a.out.stat().st_size)
