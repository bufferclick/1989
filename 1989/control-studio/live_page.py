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
    for index,(name,label) in enumerate(SELECTORS):
        t=move('ButtonSelect_'+name);trid=bank.named(ROOT+'/ButtonSelect_'+name).path_id
        btn=component(t,'UnityEngine.UI.Button');calls=bank.existing(btn.path_id)['m_OnClick']['m_PersistentCalls']['m_Calls'];require([c['m_MethodName'] for c in calls]==['CustomizeUI'],'Unexpected selector action');calls.insert(0,copy.deepcopy(sound))
        t.update(m_AnchorMin=xy(.5,.5),m_AnchorMax=xy(.5,.5),m_AnchoredPosition=xy((index%3-1)*312,136 if index<3 else -56))
        # Parent the caption to its selector so the native placement state also
        # hides it. A decorative TMP child never receives pointer events.
        title,_=bank.trans(label,trid,rect=True,layer=layer,m_AnchorMin=xy(.5,.5),m_AnchorMax=xy(.5,.5),m_Pivot=xy(.5,.5),m_AnchoredPosition=xy(0,-41),m_SizeDelta=xy(110,30));bank.component(title,bank.body('CanvasRenderer',m_GameObject=ref(title),m_CullTransparentMesh=True));v=copy.deepcopy(level.typed(font));v.update(m_GameObject=ref(title),m_text=label,m_RaycastTarget=False,m_fontSize=20.,m_fontSizeBase=20.,m_fontSizeMin=18.,m_fontSizeMax=20.,m_enableAutoSizing=True,m_enableWordWrapping=False);bank.component(title,bank.insert(font,v))
    line=move('Line');line['m_AnchoredPosition']=xy(0,238)
    # Make the Pause entry explicitly activate the new picker as well as the
    # existing canvas. Never launch a preset Activity or ask to re-sign.
    calls=bank.existing(entry.path_id)['m_OnClick']['m_PersistentCalls']['m_Calls'];activate=copy.deepcopy(one((c for c in calls if c['m_MethodName']=='SetActive' and c['m_Target']==ref(panel) and c['m_Arguments']['m_BoolArgument']),'Pause route'));activate['m_Target']=ref(g);calls.append(activate)
    return bank.finish()
