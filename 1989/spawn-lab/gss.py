"""The shipping selector. Two independent destinations follow the transforms that
EnemyController actually references. All selection receivers are in the title;
only their renderless endpoints live in the shared asset bank used by both scenes.
"""
import copy
import math
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'game-settings'))
from menu_scene import Page
from markers import empty,event_clip
from selector import Bank,COMMON,POINTS,ROOMS,PRESET,quat,segment,xy,ext,ref,one,require,SLIDER,SLIDER_TYPE,read


# Preserve the shipped index order. These are nearby named house objects in
# Mobile 1.3.3, not guessed room volumes or the Pos1..4 field order (3,2,1,4).
GRANDPA=(('GrandpaStartPos1','Near garage car','Granny_SomeOthers/Garage/Car/OldRustyCar/CarDoorInteract'),
         ('GrandpaStartPos2','Near upstairs bedrooms','Granny_SomeOthers/BedroomFurniture1/Mesh_Bedroom1/PlayerBlockage_NavigationEnemy'),
         ('GrandpaStartPos3','Near backyard playhouse','Granny_SomeOthers/BackyardHouse/PlayhouseBackyard/Playhouse'),
         ('GrandpaStartPos4','Near old house door','DoorsAndClosets/OldHouseWoodenDoor'))
ROOM_MAP='mobile-1.3.3/landmarks'

def author(level,title_bytes,scene,common_bytes):
    ui=Page(level,title_bytes);title=ui.bank;run=Bank(scene,level);common=Bank(read(common_bytes),level,title.sf,scene=False)
    controller=one((o for o in scene.objects.values() if o.type.name=='MonoBehaviour' and level.script(o)==('Assembly-CSharp','EnemyController')),'enemy destinations')
    values=run.existing(controller.path_id);preset=title.named(PRESET).read_typetree();ui_go=title.named('UI').path_id
    _,root=title.trans('1989 GSS receivers',ui_go,rect=True);inp=title.sf.objects[4542];input_tree=level.typed(inp);field=next(k for k in ('m_OnValueChanged','m_OnValueChange') if k in input_tree)
    def receiver(go,calls):
        v=empty(level.node(inp));v.update(m_GameObject=ref(go),m_Enabled=1,m_Script=input_tree['m_Script'],m_ReadOnly=True,m_CharacterLimit=2)
        v[field]['m_PersistentCalls']['m_Calls']=calls;title.component(go,title.insert(inp,v))
    parent=preset['m_Father']['m_PathID'];anchor=preset['m_AnchorMin'];p=preset['m_AnchoredPosition'];require(anchor==preset['m_AnchorMax'],'Unexpected Item Preset anchors')
    options=title.named('UI/SecondPart').read().m_GameObject.m_PathID;group_proto=next(o for o in title.sf.objects.values() if o.type.name=='CanvasGroup')
    groups=[o for c in title.existing(options)['m_Component'] for o in [title.sf.objects[c['component']['m_PathID']]] if o.type.name=='CanvasGroup']
    if groups:group,=groups;idx=group.path_id
    else:
        v=copy.deepcopy(group_proto.read_typetree());v.update(m_GameObject=ref(options),m_Enabled=1,m_Alpha=1.,m_BlocksRaycasts=True,m_Interactable=True,m_IgnoreParentGroups=False);idx=title.insert(group_proto,v);title.component(options,idx)
    alpha=lambda v:ui.call('set_alpha',idx,'UnityEngine.CanvasGroup, UnityEngine.UIModule',4,v)
    go,_=title.trans('1989 gss show',root,rect=True);receiver(go,[alpha(1.)]);ui.control('GSS',parent,p['x'],p['y']-120,244,82,[alpha(0.),ui.url('roto1989-game://settings/gss')],50,anchor=(anchor['x'],anchor['y']))
    # Restore on every *title scene* load, not merely when opening GSS. Resolves
    # after the receivers exist and independently of the loading presentation.
    proto=next(o for o in level.shared.objects.values() if o.type.name=='AnimationClip');go,_=title.trans('1989 GSS ready',root,rect=True)
    clip=title.new();title.out.bodies[clip]=(title.out.native_type(proto),event_clip(title.sf,[(.02,'set_text',{'data':'a'})],'1989 room choices ready'))
    title.component(go,title.body('Animation',m_GameObject=ref(go),m_Enabled=1,m_Animation=ref(clip),m_Animations=[ref(clip)],m_PlayAutomatically=True,m_WrapMode=1,m_CullingType=0));receiver(go,[ui.url('roto1989-game://runtime/gss-ready')])
    slider=ui.component(PRESET,SLIDER);center=xy(0,.5);granny=None
    for actor,names in [('Granny',POINTS),('Grandpa',[n for n,_,_ in GRANDPA])]:
        markers=[run.named(f'Entities/{actor}-Stuff/{actor}_SpawnPoints/'+n).path_id for n in names];points=[run.world(i) for i in markers]
        if actor=='Granny':granny=dict(zip(ROOMS,points))
        else:
            for point,(_,label,landmark) in zip(points,GRANDPA,strict=True):
                near=[run.world(t.path_id) for go,t in run.tr.items() if run.names[go]==landmark.rsplit('/',1)[-1] and run.path(t.path_id)=="Granny's House/"+landmark]
                require(near and min(math.dist(point,q) for q in near)<4.,'Different stock landmark for '+label)
        fields=[f'Pos{i}{actor}' for i in range(1,5)]
        require(all(values[k]['m_FileID']==0 for k in fields) and {values[k]['m_PathID'] for k in fields}==set(markers),'Different '+actor+' spawn bindings')
        _,endpoint=common.trans('1989 '+actor+' spawn origin',pos=points[0]);relays=[]
        for i,(a,b) in enumerate(zip(points,points[1:])):
            size,q=segment(a,b);_,rail=common.trans('1989 '+actor+' segment '+str(i),endpoint,rect=True,rotation=quat(q),m_Pivot=center,m_AnchorMin=center,m_AnchorMax=center,m_SizeDelta=xy(size,0))
            _,endpoint=common.trans('1989 '+actor+' endpoint '+str(i),rail,rect=True,rotation=quat((*(-v for v in q[:3]),q[3])),m_Pivot=center,m_AnchorMin=xy(0,0),m_AnchorMax=xy(0,1))
            go,_=title.trans('1989 '+actor+' range '+str(i),root,rect=True);v=empty(level.node(slider));v.update(m_GameObject=ref(go),m_Script=level.typed(slider)['m_Script'],m_Enabled=1,m_MinValue=float(i),m_MaxValue=float(i+1),m_WholeNumbers=True,m_Value=float(i),m_HandleRect=ext(title.sf,COMMON,endpoint));s=title.insert(slider,v);title.component(go,s);relays.append(s)
        for i in range(4):
            go,_=title.trans('1989 '+actor+' room '+str(i),root,rect=True);receiver(go,[ui.call('set_value',s,SLIDER_TYPE,4,float(i)) for s in relays])
        for k in fields:values[k]=ext(scene,COMMON,endpoint)
    return {'level0':title.finish(),'level1':run.finish(),COMMON:common.finish()},granny
