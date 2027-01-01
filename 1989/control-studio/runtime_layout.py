"""A scene-local runtime host for the six *existing* input families. No input replay,
script injection, extra raycast surface, per-frame polling, or game code replacement.
The host sends fixed strings to ordinary uGUI InputFields. Their serialized string
UnityEvents select constant legacy clips on non-rendering, full-stretch parents.
Until a live edit these parents are identity transforms. Unity still owns the real
Button, Joystick, Image, TMP text, original preference reader, and touch stream.
"""
import copy
from selector import ref,xy,ext
from recipe import one,require
from markers import empty,encode,child,element
from UnityPy.helpers.Tpk import get_typetree_node

KEYS=('Joystick','Settings','Crouch','Main','Drop','Use')

def curve_clip(sf,name,props,path='',scale=None):
    n=get_typetree_node(74,sf.version);clip=empty(n);clip.update(m_Name=name,m_Legacy=True,m_SampleRate=60.,m_WrapMode=8)
    group='m_FloatCurves' if scale is None else 'm_ScaleCurves';node=element(child(n,group));k=element(child(child(node,'curve'),'m_Curve'))
    for attr,value,cls in props if scale is None else [(None,scale,None)]:
        c=empty(node);c['path']=path
        if attr is not None:c.update(attribute=attr,classID=cls)
        key=empty(k);key['value']=value;c['curve'].update(m_Curve=[key,dict(key,time=.02)],m_PreInfinity=2,m_PostInfinity=2,m_RotationOrder=4);clip[group].append(c)
    return encode(n,clip,sf)

def build(bank,level,entry,roots):
    from scene_signal import signal
    sf=bank.sf;title=level.title_ui;inp=title.objects[4542];require(level.script(inp)[1]=='UnityEngine.UI.InputField','Missing stock text signal receiver')
    group=next(o for o in title.objects.values() if o.type.name=='CanvasGroup');clip_proto=next(o for o in level.shared.objects.values() if o.type.name=='AnimationClip');clip_type=bank.out.native_type(clip_proto)
    # The same normalized coordinate clips serve every family and aspect ratio.
    def clip(name,props,path='',scale=None):
        idx=bank.new();bank.out.bodies[idx]=(clip_type,curve_clip(sf,name,props,path,scale));return ref(idx)
    grid=256
    # Translate a full-size play rectangle; never collapse the stick's parent
    # to zero width/height. Its input math and the CanvasScaler still need the
    # real rect even after its centre has moved. At 128 the wrapper is identity.
    axis={a:[clip(a+str(i),[('m_AnchorMin.'+a,i/grid-.5,224),('m_AnchorMax.'+a,i/grid+.5,224)]) for i in range(grid+1)] for a in ('x','y')}
    alpha=[clip('a'+str(i),[('m_Alpha',i/100,225)]) for i in range(0,101,5)]
    def anim(go,clips):
        obj=bank.body('Animation',m_GameObject=ref(go),m_Enabled=1,m_Animations=clips,m_PlayAutomatically=False,m_WrapMode=8,m_CullingType=0);bank.component(go,obj);return obj
    def stretch(parent,name):
        return bank.trans(name,parent,rect=True,m_AnchorMin=xy(0,0),m_AnchorMax=xy(1,1),m_Pivot=xy(.5,.5))
    layer=bank.named('UI_Elements').path_id;_,signals=bank.trans('1989 layout signals',layer,rect=True)
    def receive(name,targets):
        go,_=bank.trans(name,signals,rect=True);n=level.node(inp);v=empty(n);ptr=inp.parse_monobehaviour_head().m_Script
        v.update(m_GameObject=ref(go),m_Enabled=1,m_Script=ext(sf,title.externals[ptr.m_FileID-1].path,ptr.m_PathID),m_CharacterLimit=12,m_ReadOnly=True,m_AsteriskChar=42)
        field=next(k for k in ('m_OnValueChanged','m_OnValueChange') if k in v);cn=element(child(child(child(n,field),'m_PersistentCalls'),'m_Calls'))
        calls=[]
        for target in targets:
            call=empty(cn);call.update(m_Target=ref(target),m_TargetAssemblyTypeName='UnityEngine.Animation, UnityEngine.AnimationModule',m_MethodName='CrossFade',m_Mode=0,m_CallState=2)
            if name.startswith('1989 Joystick '):calls.append(dict(call,m_Mode=1,m_MethodName='Stop'))
            calls.append(call)
            if name.startswith('1989 Joystick '):calls.append(dict(call,m_Mode=1,m_MethodName='Sample'))
        v[field]['m_PersistentCalls']['m_Calls']=calls;bank.component(go,bank.insert(inp,v))
    for key in KEYS:
        targets={d:[] for d in 'xysaz'}
        for g in sorted(roots[key]):
            rt=bank.tr[g];t=bank.existing(rt.path_id);parent=t['m_Father']['m_PathID'];name=bank.names[g];require(t['m_Pivot']==xy(.5,.5) and t['m_AnchorMin']==t['m_AnchorMax'],'Unexpected HUD input rectangle')
            siblings=bank.existing(parent)['m_Children'];slot=siblings.index(ref(rt.path_id));cur=parent
            for d in 'xyasz':
                go,tr=stretch(cur,'1989 '+key+d);cur=tr
                if d=='x':
                    # Keep the exact sibling/raycast order of competing controls.
                    require(siblings.pop()==ref(tr),'Unexpected mount order');siblings[slot]=ref(tr)
                if d in axis:clips=axis[d]
                elif d=='a':
                    val=copy.deepcopy(group.read_typetree());val.update(m_GameObject=ref(go),m_Alpha=1.,m_Interactable=True,m_BlocksRaycasts=True,m_IgnoreParentGroups=False,m_Enabled=1);bank.component(go,bank.insert(group,val));clips=alpha
                elif d=='s':
                    scale=t['m_LocalScale'];clips=[clip('s'+str(i),[],path='1989 '+key+'z/'+name,scale={a:scale[a]*(i/100 if a in 'xy' else 1.) for a in 'xyz'}) for i in range(50,201,5)]
                else:
                    # The centre of the translated play area is the requested
                    # screen point. Only an explicitly positioned pad uses it.
                    attrs=[(field+'.'+a,value,224) for a in 'xy' for field,value in [('m_AnchorMin',.5),('m_AnchorMax',.5),('m_AnchoredPosition',0.)]]
                    restore=[(field+'.'+a,t[field][a],224) for a in 'xy' for field in ('m_AnchorMin','m_AnchorMax','m_AnchoredPosition')]
                    clips=[clip('align',attrs,name),clip('authored',restore,name)]
                targets[d].append(anim(go,clips))
            bank.existing(cur)['m_Children'].append(ref(rt.path_id));t['m_Father']=ref(cur)
        for d,values in targets.items():receive('1989 '+key+' '+d,values)
    from touch_signals import install
    install(bank,level,entry,level.typed(entry)['m_OnClick']['m_PersistentCalls']['m_Calls'])
    # Keep Pause open behind the touch shield. Resume remains the real game's action.
    e=bank.existing(entry.path_id);calls=e['m_OnClick']['m_PersistentCalls']['m_Calls'];c=copy.deepcopy(calls[-1]);c.update(m_Target=ref(0),m_TargetAssemblyTypeName='UnityEngine.Application, UnityEngine.CoreModule',m_MethodName='OpenURL',m_Mode=5,m_CallState=2);c['m_Arguments']['m_StringArgument']='roto1989-game://runtime/controls';e['m_OnClick']['m_PersistentCalls']['m_Calls']=[x for x in calls if x['m_MethodName']=='Play']+[c]
    # These are three separately activated root Canvases, NOT children of the
    # MainUIElements Canvas. A Play signal on the button canvas doesn't mean
    # that either mobile control can accept animation messages yet.
    for path,route in [('MainUIElements','hud-ready'),('Mobile_Port/JoystickParent','stick-ready'),('Mobile_Port/CrouchButtonParent','crouch-ready')]:
        tr=bank.named('UI_Elements/'+path);parent=sf.objects[tr.read().m_GameObject.m_PathID]
        require(any(sf.objects[row['component']['m_PathID']].type.name=='Canvas' for row in parent.read_typetree()['m_Component']),'Missing input canvas '+path)
        signal(bank,level,tr.path_id,'1989 '+route,route,sf.objects[27883])
    return bank.finish()
