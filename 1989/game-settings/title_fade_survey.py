"""Read the pinned stock title's transition, not pixels from a stopped device.
Lists the authored components on MainMenu.BlackFade and any serialized UI consumers.
Does not modify the APK or imply that an animation is running on a device.
"""
import json


def inspect(level, scene, common):
    from selector import Bank
    bank = Bank(scene, level)
    manager, = [o for o in scene.objects.values() if o.type.name == 'MonoBehaviour' and level.script(o)[1] == 'MainMenu']
    target = level.typed(manager)['BlackFade']
    assert target['m_FileID'] == 0
    obj = scene.objects[target['m_PathID']]
    if obj.type.name == 'GameObject':game = obj.path_id
    elif obj.type.name == 'MonoBehaviour':game = obj.parse_monobehaviour_head().m_GameObject.m_PathID
    else:game = obj.read().m_GameObject.m_PathID
    root = bank.path(bank.tr[game].path_id)
    names = {p.path_id:bank.path(p.path_id) for p in bank.tr.values()}
    rows, ids = [], set()
    for go, tr in bank.tr.items():
        path = names[tr.path_id]
        if path != root and not path.startswith(root+'/'):continue
        t = scene.objects[go].read_typetree(); ids.add(go)
        row = {'path':path, 'gameObject':go, 'active':t['m_IsActive'], 'components':[]}
        for entry in t['m_Component']:
            o = scene.objects[entry['component']['m_PathID']]; ids.add(o.path_id)
            mono = o.type.name == 'MonoBehaviour'; kind = level.script(o)[1] if mono else o.type.name
            data = level.typed(o) if mono else o.read_typetree()
            fields = {k:v for k,v in data.items() if k in ('m_Alpha','m_Enabled','m_Color','m_RaycastTarget','m_BlocksRaycasts','m_Interactable','m_CullingMode','m_UpdateMode','m_Animation','m_Animations','m_PlayAutomatically','m_Controller','m_WrapMode','m_Sprite')}
            if mono and level.script(o)[0]=='Assembly-CSharp':
                fields.update({k:v for k,v in data.items() if k not in ('m_Script','m_GameObject','m_Name') and isinstance(v,(int,float,bool,dict)) and len(str(v))<150})
            row['components'].append([kind, o.path_id, fields])
        rows.append(row)
    # Only listener names and UI/control paths; PPtrs in another bank cannot target this object.
    users=[]
    for o in scene.objects.values():
        if o.type.name != 'MonoBehaviour' or level.script(o)[1] != 'UnityEngine.UI.Button':continue
        b = level.typed(o)
        for c in b['m_OnClick']['m_PersistentCalls']['m_Calls']:
            ref = c['m_Target']
            if ref['m_FileID']==0 and ref['m_PathID'] in ids:
                users.append([names[bank.tr[b['m_GameObject']['m_PathID']].path_id], c['m_MethodName'], c['m_Arguments'].get('m_BoolArgument')])
    assets=[[o.type.name,o.path_id,o.peek_name()] for sf in (scene,common) for o in sf.objects.values()
            if o.type.name in ('AnimatorController','AnimationClip') and any(word in (o.peek_name() or '').lower() for word in ('fade','black','startmenu'))]
    print('::notice title=Stock title transition::'+json.dumps(dict(target=[obj.type.name,obj.path_id],objects=rows,listeners=users,assets=assets),separators=(',',':')),flush=True)
