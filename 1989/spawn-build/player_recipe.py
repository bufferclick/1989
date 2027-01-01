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
from positions import starts,bank_start,param
from splices import compose,retained_interval


def build(apk,world,existing_intro,hud_out=None,skin_dir=None):
    if hud_out:
        sys.path.append(str(HERE/'control-studio'));import hud_recipe
    with stock_zip(apk) as z:
        raw=z.read(ASSET);level=Level(z,raw);data,_=select(raw,re.compile(r'level0|sharedassets0\.assets'));data['level1']=level.sf.reader.bytes
        wake=json.loads((HERE/'mod-studio/app/src/main/recipes/wake.json').read_bytes())
        require(all(r['stock']==STOCK for r in (world,wake,existing_intro)),'Mismatched built-in recipe')
        rows,banks=directory(raw)[2:];te,slot,_=title_edits(data['level0']);ie=make_markers(z,raw)['level1']
        ib=existing_intro['blocks'];restore=one((r for r in ib if 'restoreAt'in r),'Missing restore parameter');restore_offset=starts(rows,ib)[restore['sourceAt']]+restore['restoreAt']-banks['level1'][0]
        ib_starts=starts(rows,ib);intro_args=[(ib_starts[r['sourceAt']]+off-banks['level1'][0],v) for r in ib for off,v in r.get('introArgs',[])]
        require(len(intro_args)==8,'Incomplete configurable intro')
        variants={};controls={};plain={};menus={}
        if hud_out:
            level.title_common=read(data[COMMON]);level.title_ui=read(data['level0'])
            sys.path.insert(0,str(HERE/'game-settings'));from menu_scene import author as menu_page
            from bundle import pack_reservation
        if skin_dir:
            require(hud_out is not None,'Mixed visual layouts require the HUD author')
            sys.path.insert(0,str(HERE/'skin-studio'));from skin_recipe import ComposedSkin,skin_parameter
            visual=ComposedSkin(level,data)
        written=set()
        def package(merged,added,t,i,hud=None,skin=()):
            if hud_out:
                title=bytes(apply_edits(data['level0'],merged['level0']));key=sha(title)
                if key not in menus:menus[key]=menu_page(level,title)
                last=menus[key];merged=dict(merged,level0=compose(len(data['level0']),merged['level0'],last));added=dict(added,level0=compose(len(base['level0']),added['level0'],last))
                skin=[(k,bank,retained_interval(at,len(v),last) if bank=='level0' else at,v) for k,bank,at,v in skin]
            blocks,growth=plan(raw,merged,presentation=bool(hud_out));pos=starts(rows,blocks);headers={}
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
                p=bank_start(banks,'level1',growth)+retained_interval(restore_offset,4,added['level1']);r,at=param(blocks,pos,p,4) ;r['restoreAt']=at
                for off,v in intro_args:
                    r,at=param(blocks,pos,bank_start(banks,'level1',growth)+retained_interval(off,4,added['level1']),4);r.setdefault('introArgs',[]).append([at,v])
            if hud:
                fields=hud;start=bank_start(banks,'level1',growth)
                for a,name,op,stock in fields:
                    r,at=param(blocks,pos,start+a,4);r.setdefault('hud',[]).append([at,name,op,stock])
            for field,bank,offset,expected in skin:
                r,at=param(blocks,pos,bank_start(banks,bank,growth)+offset,len(expected));skin_parameter(r,field,at,expected)
            for row in blocks:
                n,c,f=row['layout'];at=row['sourceAt'];b=apply_edits(expand(raw[at:at+c],f&63,n),[(p,k,base64.b64decode(v)) for p,k,v in row['edits']]);require(sha(b)==row['after'],'Output block changed')
                for field,_,_,expected in skin:
                    if field=='stockParts':continue
                    if field in row:require(b[row[field]:row[field]+len(expected)]==expected,'Wrong composed '+field)
                for off,f,m in row.get('stockParts',[]):require(struct.unpack_from('<iq',b,off)==(f,m),'Wrong composed costume field')
                for off,_,_,stock in row.get('hud',[]):require(struct.unpack_from('<f',b,off)==(stock,),'Wrong HUD parameter')
                for off,v in row.get('introArgs',[]):require(struct.unpack_from('<f',b,off)==(v,),'Wrong composed intro speed')
                if 'restoreAt' in row:require(struct.unpack_from('<f',b,row['restoreAt'])==(1.,),'Not a base clock')
                if 'titleLengthAt' in row:
                    p=row['titleLengthAt'];wanted=(slot['prefix']+'X'*slot['max']+slot['suffix']).encode();require(b[p:p+4]==struct.pack('<I',len(wanted)) and b[p+4:p+4+len(wanted)]==wanted,'Not the reserved subtitle')
            if hud_out:pack_reservation(blocks)
            return {'headers':headers,'blocks':blocks}
        def write_skin(key,previous,additions,t,i,hud=None):
            if not skin_dir or key=='----':return # standalone visual recipe also supports the two test cameras
            merged,last,mesh,params=visual.append(previous)
            added={n:compose(len(base[n]),additions[n],last[n]) for n in previous}
            result=package(merged,added,t,i,hud,params)|{'stock':STOCK,'key':key,'meshId':mesh}
            (skin_dir/('visual-'+key+'.json')).write_text(json.dumps(result,separators=(',',':'),allow_nan=False)+'\n')
            written.add(key)
        for t,i in ((False,False),(True,False),(False,True),(True,True)):
            key=('t' if t else '-')+('i' if i else '-');old={'level0':te if t else [],'level1':ie if i else [],COMMON:[]}
            base={n:bytes(apply_edits(data[n],edits)) if edits else data[n] for n,edits in old.items()};added,points=author_banks(level,base['level0'],read(base['level1']),base[COMMON]);merged={}
            for name,edits in added.items():
                merged[name]=compose(len(data[name]),old[name],edits)
                require(apply_edits(data[name],merged[name])==apply_edits(base[name],edits),'Composition changed '+name)
            variants[key]=package(merged,added,t,i)
            if hud_out:
                plain[key]=package(old,{n:[] for n in old},t,i)
                for rooms in (False,True):
                    prev=merged if rooms else old
                    section=bytes(apply_edits(data['level1'],prev['level1']))
                    additions={n:(added[n] if rooms else []) for n in old}
                    prefix=key+('r' if rooms else '-')
                    write_skin(prefix+'-',prev,additions,t,i)
                    more,fields=hud_recipe.author(level,section)
                    combined=dict(prev,level1=compose(len(data['level1']),prev['level1'],more))
                    additions={n:(added[n] if rooms else []) for n in old}
                    additions['level1']=compose(len(base['level1']),additions['level1'],more)
                    controls[prefix]=package(combined,additions,t,i,fields)
                    write_skin(prefix+'b',combined,additions,t,i,fields)
        if skin_dir:require(len(written)==15,'Missing mixed visual layout')
        if hud_out:hud_out.with_name('base-layouts.json').write_text(json.dumps(dict(schema=1,stock=STOCK,variants=plain),separators=(',',':'))+'\n')
        if hud_out:hud_out.write_text(json.dumps(dict(schema=1,stock=STOCK,variants=controls),separators=(',',':'))+'\n')
    return {'schema':1,'stock':STOCK,'variants':variants}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stock',type=Path);p.add_argument('world',type=Path);p.add_argument('intro',type=Path);p.add_argument('out',type=Path);p.add_argument('--hud',type=Path);p.add_argument('--visuals',type=Path);a=p.parse_args();a.out.write_text(json.dumps(build(a.stock,json.loads(a.world.read_bytes()),json.loads(a.intro.read_bytes()),a.hud,a.visuals),separators=(',',':'))+'\n')
