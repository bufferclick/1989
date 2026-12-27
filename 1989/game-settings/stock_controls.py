"""Summarise the pinned Mobile player's graphics build and live HUD display components.
Never export the game's textures, fonts or shader bytecode.
"""
from collections import Counter
import json


def inspect(level, globals_file, title_assets):
    from selector import Bank
    from recipe import read
    sf=level.sf; b=Bank(sf,level); ctrl=level.typed(sf.objects[26978]); out={}
    for name in ('main','use','drop','settings','crouch','joystick'):
        refs=ctrl[name+'UsageUI']; roots=set()
        for ref in refs if isinstance(refs,list) else [refs]:
            obj=sf.objects[ref['m_PathID']];g=obj.path_id if obj.type.name=='GameObject' else obj.read().m_GameObject.m_PathID
            roots.add(level.path(g))
        rows=[]
        for go in b.tr:
            path=level.path(go)
            if not any(path==r or path.startswith(r+'/') for r in roots):continue
            for ref in sf.objects[go].read_typetree()['m_Component']:
                o=sf.objects[ref['component']['m_PathID']]
                if o.type.name!='MonoBehaviour':continue
                kind=level.script(o)[1]
                if kind not in ('UnityEngine.UI.Image','UnityEngine.UI.Text','TMPro.TextMeshProUGUI'):continue
                v=level.typed(o);rows.append([path,kind,v.get('m_Sprite'),v.get('m_text',v.get('m_Text',''))])
        out[name]=rows
    print('::notice title=Gameplay HUD graphics::'+json.dumps(out,separators=(',',':')),flush=True)
    g=read(globals_file)
    for o in g.objects.values():
        if o.type.name not in ('BuildSettings','PlayerSettings','GraphicsSettings'):continue
        v=o.read_typetree();keys={k:v[k] for k in v if 'graphicsapi' in k.lower() or 'vulkan' in k.lower() or 'gles' in k.lower()}
        print('::notice title=Player graphics inputs::'+o.type.name+' '+str(keys)[:3200],flush=True)
    for sf in (read(title_assets),level.shared):
        choices=Counter(tuple(o.read_typetree().get('platforms',[])) for o in sf.objects.values() if o.type.name=='Shader')
        print('::notice title=Compiled shader platforms::'+str(choices)[:1500],flush=True)
