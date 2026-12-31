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
    for row in surfaces(level)['hits']:
        key=str(row[0]);send(key,bank.tr[row[0]].path_id,key)
    for name,path in [('play','MainUIElements'),('pause','SettingsOpened'),('editing','ControlsManagement')]:send(name,bank.named('UI_Elements/'+path).path_id,name)
    send('end',bank.named('UI_Elements').path_id,'end')
    pause=bank.named('UI_Elements/SettingsOpened').read().m_GameObject.m_PathID
    proto=next(o for o in level.title_ui.objects.values() if o.type.name=='CanvasGroup');v=copy.deepcopy(proto.read_typetree());v.update(m_GameObject=ref(pause),m_Alpha=1.,m_Interactable=True,m_BlocksRaycasts=True,m_IgnoreParentGroups=False,m_Enabled=1);group=bank.insert(proto,v);bank.component(pause,group)
    for visible in (False,True):
        call=empty(cn);call.update(m_Target=ref(group),m_TargetAssemblyTypeName='UnityEngine.CanvasGroup, UnityEngine.UIModule',m_MethodName='set_alpha',m_Mode=4,m_CallState=2);call['m_Arguments']['m_FloatArgument']=float(visible)
        listener('1989 pause '+('show' if visible else 'hide'),bank.named('UI_Elements').path_id,[call])
    # Standalone touch mods keep Controls Positioning's stock navigation, rather
    # than silently installing the Better Controls editor with either pack.
    listener('1989 original positioning',bank.named('UI_Elements/SettingsOpened').path_id,[copy.deepcopy(c) for c in original if c['m_MethodName']!='Play'])
