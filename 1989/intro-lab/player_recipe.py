"""Compile the fixed phone-owned intro recipe; imported JSON can only select it, never describe edits."""
import argparse,base64,json,struct
from pathlib import Path
from bundle import header,plan
from markers import SCENE,make_markers
from recipe import ASSET,STOCK,directory,expand,sha,b64,require,stock_zip
from scene import apply_edits

ROOT=Path(__file__).resolve().parents[1]

def apply(row,data):
    result=apply_edits(data,[(p,n,base64.b64decode(s)) for p,n,s in row['edits']]);require(sha(result)==row['after'],'Invalid scene block');return result


def make(apk,world):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);ops=make_markers(z,raw);blocks,growth=plan(raw,ops)
        other,other_growth=plan(raw,make_markers(z,raw,restore=2.))
        half,half_growth=plan(raw,make_markers(z,raw,multiplier=10.))
    require(growth==other_growth==half_growth and growth.keys()=={SCENE},'Not a level-local recipe')
    counts={'restoreAt':0,'introArgs':0}
    for original,restored,slower in zip(blocks,other,half,strict=True):
        n,c,flags=original['layout'];at=original['sourceAt'];stock=expand(raw[at:at+c],flags&63,n);a=apply(original,stock)
        for key,variant in [('restoreAt',restored),('introArgs',slower)]:
            require(variant['sourceAt']==at and variant['size']==len(a),'Different signal layout');b=apply(variant,stock)
            for off in range(0,len(a),4):
                if a[off:off+4]==b[off:off+4]:continue
                value=struct.unpack_from('<f',a,off)[0];probe=struct.unpack_from('<f',b,off)[0]
                if key=='restoreAt':
                    require(value==1. and probe==2. and key not in original,'Unexpected restore field');original[key]=off
                else:
                    require(value>0 and value==2*probe,'Not an intro multiplier');original.setdefault(key,[]).append([off,value])
                counts[key]+=1
    require(counts=={'restoreAt':1,'introArgs':8},'Missing enter/day/restore arguments: '+str(counts))
    title=json.loads((ROOT/'title-build/app/src/main/assets/profile.json').read_text());wake=json.loads((ROOT/'mod-studio/app/src/main/recipes/wake.json').read_text());world=json.loads(world.read_text())
    require(all(s['stock']==STOCK for s in (title,wake,world)),'Wrong existing recipe')
    layouts={'plain':None,'title':title['header'],'wake':wake['onlyWakeHeader'],'both':wake['bothHeader']};layouts.update({'world-'+k:h for k,h in world['headers'].items()})
    banks=directory(raw)[3];headers={}
    for name,base in layouts.items():
        source=base64.b64decode(base) if base else raw;shift=directory(source,full=not base)[3][SCENE][0]-banks[SCENE][0]
        shifted=[dict(b,pos=b['pos']+shift) for b in blocks];headers[name]=b64(header(source,shifted,growth,partial=bool(base)))
    # Old camera/world/branding slots keep their own block writers, in source file order.
    require(not({b['sourceAt'] for b in blocks}&{b['sourceAt'] for b in wake['blocks']+world['blocks']}),'Overlapping camera/world block')
    return dict(schema=1,stock=STOCK,blocks=blocks,headers=headers)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stock',type=Path);p.add_argument('world',type=Path);p.add_argument('output',type=Path);a=p.parse_args();r=make(a.stock,a.world);a.output.write_text(json.dumps(r,separators=(',',':'))+'\n');print('Intro markers:',len(r['blocks']),'bounded blocks;',len(r['headers']),'compatible layouts')
