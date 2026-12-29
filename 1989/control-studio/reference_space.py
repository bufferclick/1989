"""Describe the reference rectangles from the original controls to their Canvas.
Geometry and component types only. A local fraction inside a point-sized group is
not a screen fraction, even when the control can be drawn in its stock position.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'intro-lab'))
from survey import Level
from recipe import ASSET, stock_zip


def inspect(level):
    def pairs(go):
        t=level.tr[go].read_typetree()
        rect={k[2:]:[round(t[k][a],4) for a in 'xy'] for k in ('m_AnchorMin','m_AnchorMax','m_Pivot','m_AnchoredPosition','m_SizeDelta','m_LocalScale') if k in t}
        parts=[level.sf.objects[p['component']['m_PathID']] for p in level.sf.objects[go].read_typetree()['m_Component']]
        return dict(geometry=rect,components=[level.script(o)[1] if o.type.name=='MonoBehaviour' else o.type.name for o in parts],active=level.active[go])
    controls=level.typed(level.sf.objects[26978])
    for family in ('joystick','crouch','settings'):
        refs=controls[family+'UsageUI'];rows={}
        for r in refs if isinstance(refs,list) else [refs]:
            o=level.sf.objects[r['m_PathID']];go=o.path_id if o.type.name=='GameObject' else o.read().m_GameObject.m_PathID
            while go in level.names and (name:=level.path(go)) not in rows:
                rows[name]=pairs(go);go=level.trgo.get(level.parent[go])
        print('::notice title=Control reference space '+family+'::'+json.dumps(rows,separators=(',',':')),flush=True)
    for o in level.sf.objects.values():
        if o.type.name!='MonoBehaviour' or level.script(o)[1]!='UnityEngine.UI.Slider':continue
        s=level.typed(o);go=s['m_GameObject']['m_PathID'];path=level.path(go)
        if not ('sens' in path.lower() or 'volume' in path.lower()):continue
        children={level.path(g):pairs(g) for g in level.names if level.path(g).startswith(path+'/')}
        print('::notice title=Pause input surface::'+json.dumps(dict(path=path,enabled=s['m_Enabled'],interactable=s['m_Interactable'],range=[s['m_MinValue'],s['m_MaxValue']],rect=pairs(go),children=children),separators=(',',':')),flush=True)


if __name__=='__main__':
    with stock_zip(Path(sys.argv[1])) as z:inspect(Level(z,z.read(ASSET)))
