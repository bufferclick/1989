"""Disposable, paired-agent witness. Reproduce the ordinary GSS-only variant
byte for byte BEFORE adding the cameras. Never called by the player build.
"""
import json,os,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/d) for d in ('spawn-lab','spawn-build','game-settings','intro-lab')]
from selector import Bank,COMMON,apply_edits,author_banks
from survey import Level
from observer import add_observer
from bundle import plan,pack_reservation,header
from recipe import ASSET,STOCK,b64,read,select,stock_zip
from splices import compose
from menu_scene import author as menus


def prepare():
    assert os.environ.get('GSS_TEST')=='disposable-rehearsal' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
    gen=ROOT/'android/app/build/generated/player-world';file=gen/'room-layouts.json'
    recipes=json.loads(file.read_bytes());assert recipes['schema']==1 and recipes['stock']==STOCK
    wake=json.loads((ROOT/'mod-studio/app/src/main/recipes/wake.json').read_bytes());world=json.loads((gen/'world.json').read_bytes())
    def variant(edits):
        blocks,growth=plan(raw,edits,presentation=True);headers={}
        for w,g in ((False,False),(True,False),(False,True),(True,True)):
            other=[dict(row,size=row['layout'][0]) for bank in ([wake] if w else [])+([world] if g else []) for row in bank['blocks']]
            assert len({row['sourceAt'] for row in blocks+other})==len(blocks+other)
            headers[('w' if w else '-')+('g' if g else '-')]=b64(header(raw,blocks+other,growth))
        pack_reservation(blocks);return dict(headers=headers,blocks=blocks)
    with stock_zip(Path(os.environ['RUNNER_TEMP'])/'granny-legacy-v1.3.3.apk') as z:
        raw=z.read(ASSET);level=Level(z,raw);data,_=select(raw,re.compile(r'level0|sharedassets0\.assets'))
        level.title_common=read(data[COMMON]);level.title_ui=read(data['level0']);stock=level.sf.reader.bytes
        ops,_=author_banks(level,data['level0'],level.sf,data[COMMON]);ops={n:compose(len(stock if n=='level1' else data[n]),[],edits) for n,edits in ops.items()};title=bytes(apply_edits(data['level0'],ops['level0']))
        ops['level0']=compose(len(data['level0']),ops['level0'],menus(level,title))
        assert variant(ops)==recipes['variants']['--'],'Not the ordinary signed GSS, refusing to substitute a prototype'
        scene=bytes(apply_edits(stock,ops['level1']));bank=Bank(read(scene),level)
        add_observer(bank,actor='Granny',layer=30,panels=(.17,.30),bearings=False)
        add_observer(bank,actor='Grandpa',layer=29,panels=(.43,.56),hidden=(30,))
        # Existing objects may change only to attach the two markers/bearings
        # and the fixed cameras. Verify all their other fields, in particular
        # both real NavMeshAgents, the original controller and all eight inputs.
        for i,(proto,v) in bank.rows.items():
            if i not in bank.sf.objects:continue
            original=proto.read_typetree();assert proto.type.name=='Transform' and v['m_Children'][:len(original['m_Children'])]==original['m_Children'] and (v|{'m_Children':original['m_Children']})==original
        ops['level1']=compose(len(stock),ops['level1'],bank.finish());recipes['variants']['--']=variant(ops)
    file.write_text(json.dumps(recipes,separators=(',',':'))+'\n');print('Verified baseline equality. Added two isolated pairs of cameras to the rehearsal variant only.')

if __name__=='__main__':prepare()
