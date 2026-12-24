"""Build sparse app-owned spawn edits for all existing title/intro/wake/world combinations.
Use the same exact stock scene author and native UI as the device trial, WITHOUT cameras,
markers or any executable member. The archive directory comes from each actual layout;
never combine source bank offsets from independent JSON files on a phone.
"""
import argparse,base64,json,re,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE/'spawn-lab'),str(HERE/'intro-lab')]
from selector import COMMON,author_banks
from survey import Level
from recipe import ASSET,STOCK,stock_zip,directory,select,expand,b64,sha,require,one
from scene import make as title_edits,read,apply_edits
from markers import make_markers
from bundle import plan,header
from splices import compose,retained_interval


def starts(rows,blocks):
    sizes={b['sourceAt']:b['size'] for b in blocks};offset=0;out={}
    for _,at,n,c,f in rows:out[at]=offset;offset+=sizes.get(at,n)
    return out

def bank_start(banks,name,growth):
    a=banks[name][0];return a+sum(g for k,g in growth.items() if sum(banks[k])<=a)

def param(blocks,positions,p,n):
    b=one((row for row in blocks if positions[row['sourceAt']]<=p and p+n<=positions[row['sourceAt']]+row['size']),'Parameter crossed an edited block');return b,p-positions[b['sourceAt']]

def build(apk,world,existing_intro):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);level=Level(z,raw);data,_=select(raw,re.compile(r'level0|sharedassets0\.assets'));data['level1']=level.sf.reader.bytes
        wake=json.loads((HERE/'mod-studio/app/src/main/recipes/wake.json').read_bytes())
        require(all(r['stock']==STOCK for r in (world,wake,existing_intro)),'Mismatched built-in recipe')
        rows,banks=directory(raw)[2:];te,slot,_=title_edits(data['level0']);ie=make_markers(z,raw)['level1']
        ib=existing_intro['blocks'];restore=one((r for r in ib if 'restoreAt'in r),'Missing restore parameter');restore_offset=starts(rows,ib)[restore['sourceAt']]+restore['restoreAt']-banks['level1'][0]
        variants={}
        for t,i in ((False,False),(True,False),(False,True),(True,True)):
            key=('t' if t else '-')+('i' if i else '-');old={'level0':te if t else [],'level1':ie if i else [],COMMON:[]}
            base={n:bytes(apply_edits(data[n],edits)) if edits else data[n] for n,edits in old.items()};added,points=author_banks(level,base['level0'],read(base['level1']),base[COMMON]);merged={}
            for name,edits in added.items():
                merged[name]=compose(len(data[name]),old[name],edits)
                require(apply_edits(data[name],merged[name])==apply_edits(base[name],edits),'Composition changed '+name)
            blocks,growth=plan(raw,merged);pos=starts(rows,blocks);headers={}
            # Time/physics/credits and wake clips have independent settings blocks.
            for w,g in ((False,False),(True,False),(False,True),(True,True)):
                other=[dict(row,size=row['layout'][0]) for row in ((wake['blocks'] if w else [])+(world['blocks'] if g else []))]
                require(len({b['sourceAt'] for b in blocks+other})==len(blocks+other),'Overlapping independently parameterized block')
                headers[('w' if w else '-')+('g' if g else '-')]=b64(header(raw,blocks+other,growth))
            if t:
                start=bank_start(banks,'level0',growth);n=slot['objectEnd']-slot['lengthAt']
                r,at=param(blocks,pos,start+retained_interval(slot['lengthAt'],n,added['level0']),n);r.update(titleLengthAt=at,titleEnd=at+n)
                r,at=param(blocks,pos,start+retained_interval(slot['sizeAt'],4,added['level0']),4);r['titleSizeAt']=at
            if i:
                p=bank_start(banks,'level1',growth)+retained_interval(restore_offset,4,added['level1']);r,at=param(blocks,pos,p,4);r['restoreAt']=at
            for row in blocks:
                n,c,f=row['layout'];at=row['sourceAt'];b=apply_edits(expand(raw[at:at+c],f&63,n),[(p,k,base64.b64decode(v)) for p,k,v in row['edits']]);require(sha(b)==row['after'],'Output block changed')
                if 'restoreAt' in row:require(struct.unpack_from('<f',b,row['restoreAt'])==(1.,),'Not a base clock')
                if 'titleLengthAt' in row:
                    p=row['titleLengthAt'];wanted=(slot['prefix']+'X'*slot['max']+slot['suffix']).encode();require(b[p:p+4]==struct.pack('<I',len(wanted)) and b[p+4:p+4+len(wanted)]==wanted,'Not the reserved subtitle')
            variants[key]={'headers':headers,'blocks':blocks};print('Verified layout',key,'with',len(blocks),'bounded spawn/title/intro blocks',flush=True)
    return {'schema':1,'stock':STOCK,'variants':variants}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stock',type=Path);p.add_argument('world',type=Path);p.add_argument('intro',type=Path);p.add_argument('out',type=Path);a=p.parse_args();a.out.write_text(json.dumps(build(a.stock,json.loads(a.world.read_bytes()),json.loads(a.intro.read_bytes())),separators=(',',':'))+'\n')
