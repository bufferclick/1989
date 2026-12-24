"""Resolve *named built-in Unity settings* in the exact stock input. Never patch game code.
The distributed recipe contains field positions, layout/digests and bundle directories, not game assets.
"""
import base64,json,re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'wake-lab'))
from recipe import read,directory,patched_header,select,expand,require,one,sha,stock_zip,ASSET


def resolve(raw):
    _,_,rows,banks=directory(raw);name='globalgamemanagers';require(name in banks,'No plain global settings bank: '+','.join(k for k in banks if 'global' in k));data,_=select(raw,re.compile(name));sf=read(data[name]);groups={};fields={}
    for key,cls,prop,nested in [('scale','TimeManager','m_TimeScale',None),('gravity','PhysicsManager','m_Gravity','y')]:
        o=one((o for o in sf.objects.values() if o.type.name==cls),cls);t=o.read_typetree();original=o.get_raw_data();require(o.save_typetree(t)==original,'No exact settings layout for '+cls);v=t[prop] if not nested else t[prop][nested];require(v==1. if not nested else -9.82<v<-9.80,'Unexpected stock '+prop)
        if nested:t[prop][nested]=v*2
        else:t[prop]=v*2
        changed=o.save_typetree(t);idx,=[i for i in range(0,len(original),4) if original[i:i+4]!=changed[i:i+4]];require(original[idx:idx+4]==struct.pack('<f',v) and changed[idx:idx+4]==struct.pack('<f',v*2),'Not one float setting')
        at=banks[name][0]+o.byte_start+idx;pos,phys,u,c,bits=one((r for r in rows if r[0]<=at and at+4<=r[0]+r[2]),'Setting block');src=expand(raw[phys:phys+c],bits&63,u);require(src[at-pos:at-pos+4]==struct.pack('<f',v),'Wrong block location');fields[key]=dict(type=cls,field=prop+('.'+nested if nested else ''),stock=v,position=at,offset=at-pos)
        row=groups.setdefault(phys,dict(pos=pos,sourceAt=phys,layout=[u,c,bits],before=sha(src),edits=[]));row['edits'].append(dict(key=key,at=at-pos,stock=v))
    return list(groups.values()),fields


def make_recipe(raw,title,wake):
    _,_,rows,_=directory(raw);g,fields=resolve(raw)
    from boot_logos import extend
    credits=extend(raw,g);index=one((i for i,b in enumerate(rows) if b[1]==title['skip']+title['keep']),'Title window');begin=rows[index][0];end=begin+title['rawBytes'];delta=title['newBytes']-title['rawBytes'];require(all(b['pos']+b['layout'][0]<=begin or b['pos']>=end for b in g),'Overlapping settings and title');require(not({b['pos'] for b in g}&{b['pos'] for b in wake['blocks']}),'Overlapping clip block')
    result={'schema':1,'stock':wake['stock'],'fields':fields,'removedCreditSprites':credits,'blocks':g,'headers':{}}
    for w in (False,True):
        target=g+(wake['blocks'] if w else []);result['headers']['wake' if w else 'plain']=patched_header(raw,target);result['headers']['both' if w else 'title']=patched_header(base64.b64decode(title['header']),target,(end,delta))
    return result


def changed(z,raw,wake):
    import os
    r=make_recipe(raw,json.loads((ROOT/'title-build/app/src/main/assets/profile.json').read_text()),wake);Path(os.environ['RUNNER_TEMP'],'world.json').write_text(json.dumps(r,separators=(',',':'))+'\n');print('::notice title=Gameplay fields::'+json.dumps(r['fields']),flush=True)
    _,_,rows,_=directory(raw);gs={v['sourceAt']:v for v in r['blocks']};out=bytearray(base64.b64decode(r['headers']['plain']))
    for _,at,u,c,bits in rows:
        b=raw[at:at+c]
        if at in gs:
            b=bytearray(expand(b,bits&63,u));require(sha(b)==gs[at]['before'],'Wrong block')
            for e in gs[at]['edits']:
                if e['key']=='scale':struct.pack_into('<f',b,e['at'],4.)
        out+=b
    chunks,_=select(bytes(out),re.compile('globalgamemanagers'));sf=read(chunks['globalgamemanagers']);t=one((o.read_typetree() for o in sf.objects.values() if o.type.name=='TimeManager'),'TimeManager');assert t['m_TimeScale']==4.;return bytes(out)

if __name__=='__main__':
    from android_splash import recipe as android_splash
    with stock_zip(Path(sys.argv[1])) as z:
        raw=z.read(ASSET);launch=android_splash(z.read('AndroidManifest.xml'))
    print('::notice title=Stock Android splash setting::'+json.dumps(launch),flush=True)
    p=ROOT/'mod-studio/app/src/main/recipes';r=make_recipe(raw,json.loads((ROOT/'title-build/app/src/main/assets/profile.json').read_text()),json.loads((p/'wake.json').read_text()));r['androidSplash']=launch
    Path(sys.argv[2]).write_text(json.dumps(r,separators=(',',':'))+'\n');print(r['fields'])
