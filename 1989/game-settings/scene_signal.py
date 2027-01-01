"""Run a fixed, local callback when a real Unity UI branch first becomes active.
No listener on the player's touch, no timer waiting for a guessed scene load."""
from markers import pulse_clip,empty,element,child
from scene import ref
from recipe import require

def signal(bank,level,parent,label,route,slider):
    require(route in ('hud-ready','stick-ready','crouch-ready','touch/paused','touch/posture-8307','touch/posture-8726'),'Unknown local scene event');sf=bank.sf
    src=next(o for o in level.shared.objects.values() if o.type.name=='AnimationClip');idx=bank.new();typ=bank.out.native_type(src)
    bank.out.bodies[idx]=(typ,pulse_clip(sf,[(.001,0.),(.002,1.)],label))
    go,_=bank.trans(label,parent,rect=True);bank.component(go,bank.body('Animation',m_GameObject=ref(go),m_Enabled=1,m_Animation=ref(idx),m_Animations=[ref(idx)],m_PlayAutomatically=True,m_WrapMode=1,m_CullingType=0))
    n=level.node(slider);s=empty(n);s.update(m_GameObject=ref(go),m_Enabled=1,m_Script=level.typed(slider)['m_Script'],m_MaxValue=1.)
    call=empty(element(child(child(child(n,'m_OnValueChanged'),'m_PersistentCalls'),'m_Calls')));call.update(m_TargetAssemblyTypeName='UnityEngine.Application, UnityEngine.CoreModule',m_MethodName='OpenURL',m_Mode=5,m_CallState=2);call['m_Arguments']['m_StringArgument']='roto1989-game://runtime/'+route;s['m_OnValueChanged']['m_PersistentCalls']['m_Calls']=[call];bank.component(go,bank.insert(slider,s))
