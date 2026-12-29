"""Inventory the fixed Unity UI components usable by the local editor (metadata only)."""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'spawn-lab'),str(ROOT/'intro-lab')]
from selector import Bank
from survey import Level
from recipe import ASSET,select,stock_zip,read


def trial(level, title):
    from scene import apply_edits
    from runtime_layout import KEYS
    from hud_recipe import author
    level.title_ui=title
    ops,_=author(level,level.sf.reader.bytes);built=read(bytes(apply_edits(level.sf.reader.bytes,ops)));sprites=Bank(built,level)
    for key in KEYS:
        for d in 'xyasz':
            tr=sprites.named('UI_Elements/1989 layout signals/1989 '+key+' '+d);g=tr.read().m_GameObject.m_PathID
            o,=[built.objects[p['component']['m_PathID']] for p in built.objects[g].read_typetree()['m_Component'] if built.objects[p['component']['m_PathID']].type.name=='MonoBehaviour']
            if not o.parse_monobehaviour_head().m_Script.m_PathID:
                source=title.objects[4542];expected=level.typed(source);actual=o.read_typetree(nodes=level.node(source));raise ValueError(('UI relay header',o.get_raw_data()[:36].hex(),source.get_raw_data()[:36].hex(),list(expected)[:10],expected['m_Script'],actual['m_Script']))
            v=level.typed(o);assert level.script(o)[1]=='UnityEngine.UI.InputField'
            for c in v['m_OnValueChanged']['m_PersistentCalls']['m_Calls']:
                assert c['m_MethodName']=='CrossFade' and built.objects[c['m_Target']['m_PathID']].type.name=='Animation'
    print('::notice title=HUD host asset::Verified six families in the serialized house; game interaction still needs a device.',flush=True)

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
    if '--trial' in sys.argv:
        sys.path.insert(0,str(ROOT/'control-studio'));trial(level,read(data['level0']))
if __name__=='__main__':
    try:survey(Path(sys.argv[1]))
    except Exception:
        import traceback;print('::error title=HUD scene trial::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-1700:]);raise
