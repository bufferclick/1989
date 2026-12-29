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
            assert o.parse_monobehaviour_head().m_Script.m_PathID==title.objects[4542].parse_monobehaviour_head().m_Script.m_PathID
            v=level.typed(o);assert level.script(o)[1]=='UnityEngine.UI.InputField'
            for c in v.get('m_OnValueChanged',v.get('m_OnValueChange'))['m_PersistentCalls']['m_Calls']:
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
        from menu_scene import author
        from scene import apply_edits
        level.title_common=read(data['sharedassets0.assets']);title=read(bytes(apply_edits(data['level0'],author(level,data['level0']))));host=Bank(title,level)
        for path in ('UI/FirstPart/PlayB/1989 title input','UI/FirstPart/1989 audition off','UI/FirstPart/1989 audition on'):
            tr=host.named(path);obj=title.objects[tr.read().m_GameObject.m_PathID]
            for row in obj.read_typetree()['m_Component']:
                comp=title.objects[row['component']['m_PathID']]
                if comp.type.name=='MonoBehaviour':assert level.script(comp)[1] in ('UnityEngine.UI.Slider','UnityEngine.UI.InputField')
        print('::notice title=Title host asset::Read back Play readiness and both local audition receivers.',flush=True)
if __name__=='__main__':
    try:survey(Path(sys.argv[1]))
    except Exception:
        import traceback;print('::error title=HUD scene trial::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-1700:]);raise
