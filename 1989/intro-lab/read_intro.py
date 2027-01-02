"""Verify 26.12 intro step pacing and base-clock restoration in the actual exported scene. Do not infer a runtime handoff from the pack alone."""
import re,zipfile
from pathlib import Path
from markers import CONTROL,DAY,ENTER,TIME,DEBUG,GAME_OBJECT
from survey import Level
from recipe import ASSET,one,require


def inspect_scene(apk,enabled,base_scale=1., speed=20., *, mixed=False):
    from recipe import read,select
    with zipfile.ZipFile(apk) as z:
        raw=z.read(ASSET);level=Level(z,raw);banks,_=select(raw,re.compile('globalgamemanagers'));cfg=read(banks['globalgamemanagers'])
        clock=one((o.read_typetree() for o in cfg.objects.values() if o.type.name=='TimeManager'),'Time manager')
    from bed_view import readback
    readback(level,enabled)
    sf=level.sf; by_name={}
    for i,name in level.names.items():
        if name.startswith('1989 ') and (not mixed or name in ('1989 loaded','1989 day','1989 control','1989 load tick','1989 control tick')):by_name.setdefault(name,[]).append(i)
    wanted={'1989 loaded':(ENTER,speed),'1989 day':(DAY,speed),'1989 control':(CONTROL,base_scale)} if enabled else {}
    require(set(wanted)==set(by_name), 'Wrong set of intro children or diagnostic objects were shipped');result={}
    clips=set()
    for name,(host,scale) in wanted.items():
        gid,=by_name[name];require(level.path(gid)==host+'/'+name,'Wrong lifecycle parent');parent=level.trgo[level.parent[gid]]
        require(level.tr[gid].path_id in [c.m_PathID for c in level.tr[parent].read().m_Children],'Detached scene marker')
        comps=[sf.objects[v['component']['m_PathID']] for v in sf.objects[gid].read_typetree()['m_Component']];require([o.type.name for o in comps]==['RectTransform','Animation','MonoBehaviour'],'Unexpected input/renderer')
        a=comps[1].read();require(a.m_PlayAutomatically and a.m_Enabled and a.m_CullingType==0 and a.m_Animation.m_FileID==0,'Not a scene-local automatic signal')
        c=sf.objects[a.m_Animation.m_PathID];clips.add(c.path_id);clip=c.read_typetree();require(clip['m_Legacy'] and clip['m_Name']=='1989 intro edge' and all(e['functionName']=='set_value' for e in clip['m_Events']) and [e['floatParameter'] for e in clip['m_Events']]==[0.,1.],'Invalid edge')
        require(level.script(comps[2])==('UnityEngine.UI','UnityEngine.UI.Slider'),'Unexpected receiver');slider=level.typed(comps[2]);require(slider['m_Enabled'] and not slider['m_Interactable'],'Input should be disabled')
        maximum,tick,particle,e,stamp,arm=slider['m_OnValueChanged']['m_PersistentCalls']['m_Calls']
        expected=clock['Fixed Timestep'] if host==CONTROL else max(clock['Fixed Timestep'],1./60)*speed
        for method,call,target in [('set_maximumDeltaTime',maximum,clock['Maximum Allowed Timestep'] if host==CONTROL else 2*expected),('set_maximumParticleDeltaTime',particle,clock['Maximum Particle Timestep']*(1 if host==CONTROL else speed))]:
            require(call['m_TargetAssemblyTypeName']==TIME and call['m_MethodName']==method and call['m_Target']=={'m_FileID':0,'m_PathID':0} and call['m_Mode']==4 and call['m_CallState']==2 and abs(call['m_Arguments']['m_FloatArgument']-target)<1e-5,'Incorrect signed phase limit: '+method)
        require(tick['m_TargetAssemblyTypeName']==TIME and tick['m_MethodName']=='set_fixedDeltaTime' and tick['m_Mode']==4 and tick['m_CallState']==2 and abs(tick['m_Arguments']['m_FloatArgument']-expected)<1e-6, 'Wrong fixed-step budget')
        require(e['m_TargetAssemblyTypeName']==TIME and e['m_MethodName']=='set_timeScale' and e['m_Target']['m_PathID']==0 and e['m_Mode']==4 and e['m_CallState']==2 and e['m_Arguments']['m_FloatArgument']==scale,'Wrong phase or non-clock callback')
        require(stamp['m_TargetAssemblyTypeName']==DEBUG and stamp['m_MethodName']=='Log' and stamp['m_Arguments']['m_StringArgument']=='1989 intro: '+name.split(' ')[1], 'Wrong phase stamp')
        require(arm['m_TargetAssemblyTypeName']==GAME_OBJECT and arm['m_MethodName']=='SetActive' and arm['m_Mode']==6 and arm['m_Target']=={'m_FileID':0,'m_PathID':by_name['1989 control'][0]} and bool(arm['m_Arguments']['m_BoolArgument'])==(host!=CONTROL) and bool(sf.objects[gid].read().m_IsActive)==(host!=CONTROL), 'Wrong handoff arming')
        result[host]=scale
    require(len(clips)==int(enabled),'Expected one shared signal clip, not retimed game assets');return result
