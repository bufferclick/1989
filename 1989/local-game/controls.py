"""Read the author-visible layout UI's labels, positions and UnityEvent bindings on
pinned 1.3.3. No live saves. Used to exercise actual button movement in the game."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'intro-lab'))
from survey import Level
from recipe import stock_zip,ASSET

def inspect(apk):
    with stock_zip(apk) as z:l=Level(z,z.read(ASSET))
    o=l.sf.objects[26978];assert l.script(o)[1]=='ControlsAndShit'
    f=l.typed(o);print('::notice title=Layout fields::'+json.dumps(list(f)))
    def coord(i):
        tr=l.tr[i].read_typetree();return [tr[k] for k in ('m_AnchorMin','m_AnchorMax','m_AnchoredPosition','m_SizeDelta') if k in tr]
    def calls(v):
        if isinstance(v,dict):
            if 'm_MethodName' in v:yield v
            else:
                for val in v.values():yield from calls(val)
        elif isinstance(v,list):
            for val in v:yield from calls(val)
    for c in l.sf.objects.values():
        if c.type.name!='MonoBehaviour' or l.script(c)[1] not in ('UnityEngine.UI.Button','UnityEngine.UI.Slider','UnityEngine.EventSystems.EventTrigger'):continue
        i=c.parse_monobehaviour_head().m_GameObject.m_PathID;t=l.typed(c);events=[e['m_MethodName'] for e in calls(t) if e['m_Target']['m_PathID']==o.path_id]
        if events:print('::notice title=Control UI::'+json.dumps([l.path(i),events,coord(i)]))
    for key in ('mainPreviewUI','joystickPreviewUI','leaveText','buttonsActivation'):
        val=f[key];ref=val.get('m_PathID') if isinstance(val,dict) else None
        if ref in l.sf.objects:
            h=l.sf.objects[ref];i=ref if h.type.name=='GameObject' else h.read().m_GameObject.m_PathID
            print('::notice title=Layout reference::'+json.dumps([key,l.path(i),coord(i)]))

if __name__=='__main__':inspect(Path(sys.argv[1]))
