"""A new Unity chooser for Better Controls. Move the original six selectors, not a
second set of Android touch targets. Keep their actual CustomizeUI arguments and
all placement previews attached to the live game's position writer.
"""
import copy
from selector import xy
from recipe import one,require
from scene import ref

ROOT='UI_Elements/ControlsManagement'
SELECTORS=(('Hand','Interact'),('StandCrouch','Crouch'),('Drop','Drop'),('UseShoot','Use'),('Joystick','Move'),('Settings','Pause'))

def build(bank,level,entry):
    tr=bank.named(ROOT);panel=tr.read().m_GameObject.m_PathID
    layer=bank.sf.objects[panel].read().m_Layer
    g,new=bank.trans('Better Controls • live placement',tr.path_id,rect=True,layer=layer,m_AnchorMin=xy(0,0),m_AnchorMax=xy(1,1),m_Pivot=xy(.5,.5))
    children=bank.existing(tr.path_id)['m_Children']
    def move(name):
        child=bank.named(ROOT+'/'+name);t=bank.existing(child.path_id);require(t['m_Father']==ref(tr.path_id),'Unexpected placement hierarchy');children.remove(ref(child.path_id));bank.existing(new)['m_Children'].append(ref(child.path_id));t['m_Father']=ref(new);return t
    def component(t,kind):
        go=t['m_GameObject']['m_PathID'];return one((o for part in bank.sf.objects[go].read_typetree()['m_Component'] for o in [bank.sf.objects[part['component']['m_PathID']]] if o.type.name=='MonoBehaviour' and level.script(o)[1]==kind),kind)
    heading=move('OptText');font=component(heading,'TMPro.TextMeshProUGUI');bank.existing(font.path_id)['m_text']='Better Controls  ·  Choose a control';heading.update(m_AnchorMin=xy(.5,.5),m_AnchorMax=xy(.5,.5),m_AnchoredPosition=xy(0,300),m_SizeDelta=xy(1490,90))
    reset=move('ResetB');reset.update(m_AnchorMin=xy(.5,.5),m_AnchorMax=xy(.5,.5),m_AnchoredPosition=xy(0,-228));rb=level.typed(component(reset,'UnityEngine.UI.Button'));sound=one((c for c in rb['m_OnClick']['m_PersistentCalls']['m_Calls'] if c['m_MethodName']=='Play'),'Stock control feedback')
    # The editor Buttons carry placeholder (purple) graphics. Preserve the hit
    # area and callback but render the component used by the real gameplay root.
    # Drop/Use are text in the game; Move is two layered sprites, not a D-pad.
    live='UI_Elements/MainUIElements/'
    mobile='UI_Elements/Mobile_Port/'
    faces={
        'Hand':[live+'DoorActionButton'], 'StandCrouch':[mobile+'CrouchButtonParent/CrouchyStuff/ButtonActionCrouch'],
        'Drop':[live+'DropObjectAction/DropText'], 'UseShoot':[live+'RemoteUse/TextAction'],
        'Joystick':[mobile+'JoystickParent/JoystickRing',mobile+'JoystickParent/JoystickRing/Joystick'],
        'Settings':[live+'SettingsAction']}
    def hud_face(selector,parent):
        old=component(bank.existing(parent),'UnityEngine.UI.Image');bank.existing(old.path_id)['m_Color']['a']=0.
        for path in faces[selector]:
            native=bank.named(path);typ='TMPro.TextMeshProUGUI' if selector in ('Drop','UseShoot') else 'UnityEngine.UI.Image'
            source=component(native.read_typetree(),typ);v=copy.deepcopy(level.typed(source))
            w,h=(125,60) if typ.startswith('TMPro') else (60,60)
            if path.endswith('/Joystick'):w=h=36
            go,_=bank.trans('Live '+selector,parent,rect=True,layer=layer,m_AnchorMin=xy(.5,.5),m_AnchorMax=xy(.5,.5),m_Pivot=xy(.5,.5),m_SizeDelta=xy(w,h));bank.component(go,bank.body('CanvasRenderer',m_GameObject=ref(go),m_CullTransparentMesh=True))
            v.update(m_GameObject=ref(go),m_RaycastTarget=False)
            if typ.startswith('TMPro'):v.update(m_enableAutoSizing=True,m_fontSizeMin=16.,m_fontSizeMax=36.,m_HorizontalAlignment=2,m_VerticalAlignment=512)
            else:v['m_PreserveAspect']=True
            bank.component(go,bank.insert(source,v))
    for index,(name,label) in enumerate(SELECTORS):
        t=move('ButtonSelect_'+name);trid=bank.named(ROOT+'/ButtonSelect_'+name).path_id
        btn=component(t,'UnityEngine.UI.Button');calls=bank.existing(btn.path_id)['m_OnClick']['m_PersistentCalls']['m_Calls'];require([c['m_MethodName'] for c in calls]==['CustomizeUI'],'Unexpected selector action');calls.insert(0,copy.deepcopy(sound))
        t.update(m_AnchorMin=xy(.5,.5),m_AnchorMax=xy(.5,.5),m_AnchoredPosition=xy((index%3-1)*312,136 if index<3 else -56))
        hud_face(name,trid)
    line=move('Line');line['m_AnchoredPosition']=xy(0,238)
    # Make the Pause entry explicitly activate the new picker as well as the
    # existing canvas. Never launch a preset Activity or ask to re-sign.
    calls=bank.existing(entry.path_id)['m_OnClick']['m_PersistentCalls']['m_Calls'];activate=copy.deepcopy(one((c for c in calls if c['m_MethodName']=='SetActive' and c['m_Target']==ref(panel) and c['m_Arguments']['m_BoolArgument']),'Pause route'));activate['m_Target']=ref(g);calls.append(activate)
    return bank.finish()
