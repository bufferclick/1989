"""Non-rendering scene receivers. Ask the active hierarchy only on a potential
control/zone down; absent action faces do not reserve a permanent camera dead zone.
The response URL is constant, never a value supplied by a document or the player.
"""
import copy
from play_geometry import surfaces
from scene import ref
from selector import ext
from markers import empty,element,child

def install(bank,level,entry,original):
    inp=level.title_ui.objects[4542];n=level.node(inp);proto=level.typed(inp);src=inp.parse_monobehaviour_head().m_Script
    field=next(k for k in ('m_OnValueChanged','m_OnValueChange') if k in proto);cn=element(child(child(child(n,field),'m_PersistentCalls'),'m_Calls'))
    def listener(name,parent,calls):
        go,_=bank.trans(name,parent,rect=True);v=empty(n);v.update(m_GameObject=ref(go),m_Script=ext(bank.sf,level.title_ui.externals[src.m_FileID-1].path,src.m_PathID),m_Enabled=1,m_ReadOnly=True,m_CharacterLimit=12)
        v[field]['m_PersistentCalls']['m_Calls']=calls;bank.component(go,bank.insert(inp,v))
    def url(route):
        call=empty(cn);call.update(m_TargetAssemblyTypeName='UnityEngine.Application, UnityEngine.CoreModule',m_MethodName='OpenURL',m_Mode=5,m_CallState=2);call['m_Arguments']['m_StringArgument']='roto1989-game://runtime/touch/'+route
        return call
    def send(name,tr,route):listener('1989 touch '+name,tr,[url(route)])
    # Native Pause and Resume remain the stock buttons. Their actual click
    # state, not a hard-coded pause-screen coordinate, suspends the extra zone.
    for path,route in [('MainUIElements/SettingsAction','paused'),('SettingsOpened/ResumeB','resumed'),('AreYouSureUIRES/QuitB','leaving')]:
        g=bank.named('UI_Elements/'+path).read().m_GameObject.m_PathID
        btn,=[o for part in bank.sf.objects[g].read_typetree()['m_Component'] for o in [bank.sf.objects[part['component']['m_PathID']]] if o.type.name=='MonoBehaviour' and level.script(o)[1]=='UnityEngine.UI.Button']
        events=bank.existing(btn.path_id)['m_OnClick']['m_PersistentCalls']['m_Calls'];assert events
        if route=='resumed':assert any(c['m_MethodName']=='ResumeGame' for c in events)
        if route=='leaving':assert any(c['m_MethodName']=='RestartP' for c in events)
        events.append(url(route))
    from scene_signal import signal
    signal(bank,level,bank.named('UI_Elements/SettingsOpened').path_id,'1989 touch pause screen','touch/paused',bank.sf.objects[27883])
    # Route a posture click through its original static slide/crouch listeners.
    # Its physical finger never appears as a second movement/camera touch. Do
    # not use this path for hold-to-use controls, which need native pointer events.
    for row in surfaces(level)['hits']:
        if row[1]!=2:continue
        go=row[0];tr=bank.tr[go].path_id;key=str(go)
        btn,=[o for c in level.sf.objects[go].read_typetree()['m_Component'] for o in [level.sf.objects[c['component']['m_PathID']]] if o.type.name=='MonoBehaviour' and level.script(o)[1]=='UnityEngine.UI.Button']
        events=copy.deepcopy(level.typed(btn)['m_OnClick']['m_PersistentCalls']['m_Calls']);assert events
        for c in events:
            if c['m_Mode']==0:c['m_Mode']=1 # ButtonClickedEvent had no dynamic argument
        listener('1989 touch press '+key,tr,events)
        signal(bank,level,tr,'1989 posture '+key,'touch/posture-'+key,bank.sf.objects[27883])
    # Acknowledge from the next animation evaluation, after the actual Joystick
    # RectTransform has been sampled. No second joystick or Android sprite.
    from markers import event_clip
    proto=next(o for o in level.shared.objects.values() if o.type.name=='AnimationClip');idx=bank.new();bank.out.bodies[idx]=(bank.out.native_type(proto),event_clip(bank.sf,[(.024,'set_text',{'data':'a'})],'mounted'))
    parent=bank.named('UI_Elements/Mobile_Port/JoystickParent').path_id;go,tr=bank.trans('1989 stick acknowledgement',parent,rect=True)
    anim=bank.body('Animation',m_GameObject=ref(go),m_Enabled=1,m_Animations=[ref(idx)],m_PlayAutomatically=False,m_WrapMode=1,m_CullingType=0);bank.component(go,anim)
    v=empty(n);v.update(m_GameObject=ref(go),m_Script=ext(bank.sf,level.title_ui.externals[src.m_FileID-1].path,src.m_PathID),m_Enabled=1,m_ReadOnly=True,m_CharacterLimit=2);v[field]['m_PersistentCalls']['m_Calls']=[url('mounted')];receiver=bank.insert(inp,v);bank.component(go,receiver)
    def call(obj,typ,method,mode,value=None):
        c=empty(cn);c.update(m_Target=ref(obj),m_TargetAssemblyTypeName=typ,m_MethodName=method,m_Mode=mode,m_CallState=2)
        if value is not None:c['m_Arguments']['m_StringArgument']=value
        return c
    animation='UnityEngine.Animation, UnityEngine.AnimationModule'
    listener('1989 touch mount',tr,[call(receiver,'UnityEngine.UI.InputField, UnityEngine.UI','SetTextWithoutNotify',5,'_'),call(anim,animation,'Stop',1),call(anim,animation,'CrossFade',5,'mounted')])
    for row in surfaces(level)['hits']:
        key=str(row[0]);send(key,bank.tr[row[0]].path_id,key)
    for name,path in [('play','MainUIElements'),('pause','SettingsOpened'),('editing','ControlsManagement')]:send(name,bank.named('UI_Elements/'+path).path_id,name)
    send('end',bank.named('UI_Elements').path_id,'end')
    # Standalone touch mods keep Controls Positioning's stock navigation, rather
    # than silently installing the Better Controls editor with either pack.
    listener('1989 original positioning',bank.named('UI_Elements/SettingsOpened').path_id,[copy.deepcopy(c) for c in original if c['m_MethodName']!='Play'])
