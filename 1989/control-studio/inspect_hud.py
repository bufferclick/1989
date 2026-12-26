"""Inspect authored UI bindings and visible skinned renderers, never export mesh data, textures or game code."""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'intro-lab'),str(ROOT/'local-game')]
from survey import Level
from recipe import ASSET,stock_zip
from portable_keys import stock_names

NAMES=('Main','Drop','Crouch','Use','Joystick','Settings')

def inventory(level):
    obj=level.sf.objects[26978];assert level.script(obj)[1]=='ControlsAndShit';f=level.typed(obj);result={}
    for name in NAMES:
        ref=f[name.lower()+'UsageUI'];refs=ref if isinstance(ref,list) else [ref];paths=set()
        for r in refs:
            assert r['m_FileID']==0;o=level.sf.objects[r['m_PathID']];go=o.path_id if o.type.name=='GameObject' else o.read().m_GameObject.m_PathID;paths.add(level.path(go))
        rows=[]
        for g in level.names:
            p=level.path(g)
            if not any(p==path or p.startswith(path+'/') for path in paths):continue
            tr=level.tr[g].read_typetree();parts=[]
            for component in level.sf.objects[g].read_typetree()['m_Component']:
                c=level.sf.objects[component['component']['m_PathID']];k=level.script(c)[1] if c.type.name=='MonoBehaviour' else c.type.name;extra={}
                if k in ('UnityEngine.UI.Image','UnityEngine.UI.Text','TMPro.TextMeshProUGUI'):
                    t=level.typed(c);extra={k:t[k] for k in ['m_Color','m_RaycastTarget'] if k in t}
                parts.append([k,extra])
            rows.append([p,g,{k:tr[k] for k in ['m_AnchorMin','m_AnchorMax','m_Pivot','m_AnchoredPosition','m_SizeDelta','m_LocalScale'] if k in tr},parts])
        result[name]=rows
    return result

if __name__=='__main__':
    p=Path(sys.argv[1]);print('::notice title=Sensitivity names::'+json.dumps(sorted(k for k in stock_names(p) if 'sensi' in k.lower())))
    with stock_zip(p) as z:l=Level(z,z.read(ASSET))
    for name,rows in inventory(l).items():print('::notice title=HUD '+name+'::'+json.dumps(rows,separators=(',',':'))[:10000],flush=True)
    for o in l.sf.objects.values():
        if o.type.name!='MonoBehaviour' or l.script(o)[1]!='UnityEngine.UI.Button':continue
        g=o.parse_monobehaviour_head().m_GameObject.m_PathID;path=l.path(g)
        t=l.typed(o)
        if any(l.path(c['m_Target']['m_PathID'])=='UI_Elements/ControlsManagement' and c['m_MethodName']=='SetActive' and c['m_Arguments']['m_BoolArgument'] for c in t['m_OnClick']['m_PersistentCalls']['m_Calls']):
            print('::notice title=Positioning navigation::'+json.dumps([path,o.path_id,[[c['m_MethodName'],c['m_Target']] for c in t['m_OnClick']['m_PersistentCalls']['m_Calls']]],separators=(',',':')))
    for c in l.sf.objects.values():
        if c.type.name!='SkinnedMeshRenderer':continue
        t=c.read_typetree();path=l.path(t['m_GameObject']['m_PathID']);
        if not path.startswith('Entities/Granny-Stuff/'):continue
        m=t['m_Mesh'];print('::notice title=Skinned visual::'+json.dumps(dict(path=path,mesh=m,bones=len(t['m_Bones']),root=t['m_RootBone'],materials=len(t['m_Materials']),names=[l.names[l.trgo[v['m_PathID']]] for v in t['m_Bones']] if path.startswith('Entities/') else []),separators=(',',':')),flush=True)
