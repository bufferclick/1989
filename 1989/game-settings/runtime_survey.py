"""Inventory the fixed Unity UI components usable by the local editor (metadata only)."""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'spawn-lab'),str(ROOT/'intro-lab')]
from selector import Bank
from survey import Level
from recipe import ASSET,select,stock_zip,read


def survey(apk):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);level=Level(z,raw);data,_=select(raw,re.compile('level0|globalgamemanagers|sharedassets0.assets'))
    for name,sf in [('title',read(data['level0'])),('house',level.sf)]:
        bank=Bank(sf,level);scripts={};types=set()
        for o in sf.objects.values():
            types.add(o.type.name)
            if o.type.name!='MonoBehaviour':continue
            cls=level.script(o)[1]
            if cls in scripts or not re.search(r'InputField|EventTrigger|Constraint|ContentSizeFitter|ScrollRect|Slider|Button|Relay',cls):continue
            scripts[cls]=[o.path_id,bank.path(bank.tr[o.parse_monobehaviour_head().m_GameObject.m_PathID].path_id)]
        print('::notice title=Scene control components::'+json.dumps([name,scripts,sorted(t for t in types if 'Constraint' in t or t in ('Animator','Animation','CanvasGroup','AnimationClip'))]))
    from stock_controls import inspect
    inspect(level,data['globalgamemanagers'],data['sharedassets0.assets'])
if __name__=='__main__':survey(Path(sys.argv[1]))
