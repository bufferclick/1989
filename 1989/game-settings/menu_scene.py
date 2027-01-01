"""First-party title UI for the verified game. Use existing Canvas, TMP font, button
feedback and slider consumers. No Android overlay positioned over imagined game buttons.
"""
import copy
from selector import Bank,xy
from recipe import read,require,one
from scene import ref
from markers import empty,element,child

class Page:
    def __init__(self,level,data):
        self.bank=b=Bank(read(data),level);self.level=level
        def component(path,k):
            g=b.named(path).read().m_GameObject.m_PathID
            return one((o for p in b.sf.objects[g].read_typetree()['m_Component'] for o in [b.sf.objects[p['component']['m_PathID']]] if o.type.name=='MonoBehaviour' and level.script(o)[1]==k),path+'/'+k)
        self.component=component
        shop='UI/FirstPart/ShopB';self.image=component(shop,'UnityEngine.UI.Image');self.button=component(shop,'UnityEngine.UI.Button');self.font=component(shop+'/BuyText','TMPro.TextMeshProUGUI')
        self.layer=b.sf.objects[b.named(shop).read().m_GameObject.m_PathID].read().m_Layer
        on='m_OnClick';self.node=element(child(child(child(level.node(self.button),on),'m_PersistentCalls'),'m_Calls'))
        self.sounds=[c for c in level.typed(self.button)[on]['m_PersistentCalls']['m_Calls'] if c['m_MethodName'] in ('OnClickSound','set_volume')]
        require(any(c['m_MethodName']=='OnClickSound' for c in self.sounds),'Missing title button sound')
    def call(self,method,target,kind,mode,arg=None):
        c=empty(self.node);c.update(m_Target=ref(target),m_TargetAssemblyTypeName=kind,m_MethodName=method,m_Mode=mode,m_CallState=2)
        if arg is not None:c['m_Arguments'][{3:'m_IntArgument',4:'m_FloatArgument',5:'m_StringArgument',6:'m_BoolArgument'}[mode]]=arg
        return c
    def active(self,g,on):return self.call('SetActive',g,'UnityEngine.GameObject, UnityEngine.CoreModule',6,on)
    def url(self,u):return self.call('OpenURL',0,'UnityEngine.Application, UnityEngine.CoreModule',5,u)
    def rect(self,name,parent,x,y,w,h,anchor=(.5,.5)):
        return self.bank.trans(name,parent,rect=True,layer=self.layer,m_AnchorMin=xy(*anchor),m_AnchorMax=xy(*anchor),m_Pivot=xy(.5,.5),m_AnchoredPosition=xy(x,y),m_SizeDelta=xy(w,h))
    def render(self,go):self.bank.component(go,self.bank.body('CanvasRenderer',m_GameObject=ref(go),m_CullTransparentMesh=True))
    def text(self,name,rect,size,plain=False):
        b=self.bank;g,_=b.trans('Caption',rect,rect=True,layer=self.layer,m_AnchorMin=xy(0,0),m_AnchorMax=xy(1,1),m_Pivot=xy(.5,.5));self.render(g)
        t=copy.deepcopy(self.level.typed(self.font));t.update(m_GameObject=ref(g),m_text=name,m_RaycastTarget=False,m_enableAutoSizing=True,m_fontSize=float(size),m_fontSizeBase=float(size),m_fontSizeMin=16.,m_fontSizeMax=float(size),m_HorizontalAlignment=2,m_VerticalAlignment=512,m_enableWordWrapping=False,m_margin=dict.fromkeys('xyzw',0.))
        if plain:t['m_fontStyle']=0
        b.component(g,b.insert(self.font,t))
    def control(self,name,parent,x,y,w,h,calls,size=46,anchor=(.5,.5),title=False):
        b=self.bank;g,r=self.rect(name,parent,x,y,w,h,anchor);self.render(g);t=copy.deepcopy(self.level.typed(self.image));t.update(m_GameObject=ref(g),m_Sprite=ref(0),m_Type=0,m_Color={'r':.052,'g':.052,'b':.052,'a':.94} if title else {'r':.07,'g':.063,'b':.06,'a':.95},m_RaycastTarget=True);image=b.insert(self.image,t);b.component(g,image)
        t=copy.deepcopy(self.level.typed(self.button));t.update(m_GameObject=ref(g),m_TargetGraphic=ref(image));t['m_Navigation']['m_Mode']=0;t['m_OnClick']['m_PersistentCalls']['m_Calls']=copy.deepcopy(self.sounds)+calls;b.component(g,b.insert(self.button,t));self.text(name,r,size,title);return g

def author(level,data):
    ui=Page(level,data);b=ui.bank
    rect=lambda p:b.named(p).read_typetree()
    play=rect('UI/FirstPart/PlayB');quit=rect('UI/FirstPart/QuitB');at=play['m_AnchoredPosition'];q=quit['m_AnchoredPosition'];require(at['x']==q['x'] and at['y']-q['y']>280,'Unexpected Play/Quit spacing')
    # Don't reveal a second, initially opaque curtain when StartupScreen hands
    # off to Play. Keep the script, active GameObject, enabled Image and every
    # later transition intact. This changes scene data, not the screen matcher.
    from entry_fade import clear_entry_curtain
    curtain=ui.component('UI/BlackFade','UnityEngine.UI.Image')
    clear_entry_curtain(b.existing(curtain.path_id),curtain.path_id,level.typed(ui.component('GameManager','MainMenu'))['BlackFade'])
    play_button=ui.component('UI/FirstPart/PlayB','UnityEngine.UI.Button');play_state=level.typed(play_button)
    require(play_state['m_Enabled'] and play_state['m_Interactable'],'Expected the active Play input component')
    inp=b.sf.objects[4542];src=level.typed(inp);n=level.node(inp);field=next(k for k in ('m_OnValueChanged','m_OnValueChange') if k in src)
    # UnitySendMessage may be serviced while the engine is handling its inbound
    # queue. Don't launch even a locally intercepted Android Intent on that stack.
    # The request only arms a non-autoplaying clip. Its later animation event
    # changes the *reply* field; an inactive/stopped Play branch can't answer.
    from markers import event_clip
    proto=next(o for o in level.shared.objects.values() if o.type.name=='AnimationClip')
    clips=[]
    for pulse in 'ab':
        idx=b.new();clips.append(ref(idx));b.out.bodies[idx]=(b.out.native_type(proto),event_clip(b.sf,[(1./60,'set_text',{'data':pulse})],pulse))
    def receiver(go,*calls):
        v=empty(n);v.update(m_GameObject=ref(go),m_Enabled=1,m_Script=src['m_Script'],m_ReadOnly=True,m_CharacterLimit=1)
        v[field]['m_PersistentCalls']['m_Calls']=list(calls);b.component(go,b.insert(inp,v))
    # SurfaceView validity can precede the entire scene. Announce the listener
    # from its own branch when the legacy animation first runs; until then the
    # host sends NO UnitySendMessage, even from a focused non-black window.
    # This is not a title-ready callback. It cannot advance or remove the cover.
    parent=b.named('UI/FirstPart/PlayB').path_id
    go,_=ui.rect('1989 title listener',parent,0,0,1,1)
    # One launch displayed Play and Quit but never delivered the single .1s
    # event. Give the authored branch several chances to announce itself, even
    # if its first frames were skipped. Distinct characters notify InputField.
    # Stop only this announcer once Locate actually runs; never loop at idle.
    listener=go;announce=[(at,'set_text',{'data':value}) for at,value in zip((.1,.6,1.5,3.,6.),'ststs',strict=True)]
    arm=b.new();b.out.bodies[arm]=(b.out.native_type(proto),event_clip(b.sf,announce,'listen'))
    b.component(go,b.body('Animation',m_GameObject=ref(go),m_Enabled=1,m_Animation=ref(arm),m_Animations=[ref(arm)],m_PlayAutomatically=True,m_WrapMode=1,m_CullingType=0))
    receiver(go,ui.url('roto1989-game://runtime/title-listening'))
    for name,reply in [('1989 native title locate','native-title-located'),('1989 native title confirm','native-title-confirmed'),('1989 title output','title-output')]:
        go,tr=ui.rect(name,parent,0,0,1,1)
        ack,_=ui.rect(name+' reply',tr,0,0,1,1)
        animation=b.body('Animation',m_GameObject=ref(ack),m_Enabled=1,m_Animations=clips,m_PlayAutomatically=False,m_WrapMode=1,m_CullingType=0)
        b.component(ack,animation);receiver(go,ui.call('CrossFade',animation,'UnityEngine.Animation, UnityEngine.AnimationModule',0))
        calls=[ui.active(listener,False)] if reply=='native-title-located' else []
        receiver(ack,*calls,ui.url('roto1989-game://runtime/'+reply))
    # Audition A/B without mixing the menu score into it. The host restores
    # the mix when the comparison page closes or goes into the background.
    for on in (False,True):
        go,_=ui.rect('1989 audition '+('on' if on else 'off'),b.named('UI/FirstPart').path_id,0,0,1,1)
        v=empty(n);v.update(m_GameObject=ref(go),m_Enabled=1,m_Script=src['m_Script'],m_ReadOnly=True,m_CharacterLimit=4)
        for target,clip in ((2095,696),(2098,707),(2105,701)):
            audio=b.sf.objects[target].read_typetree();require(audio.get('m_audioClip',audio.get('m_Resource'))=={'m_FileID':2,'m_PathID':clip} and not audio['Mute'],'Unexpected title audition source')
            v[field]['m_PersistentCalls']['m_Calls'].append(ui.call('set_mute',target,'UnityEngine.AudioSource, UnityEngine.AudioModule',6,on))
        # Fixed local acknowledgement AFTER the three real sources have been
        # muted/restored. Never call an address supplied by the input field.
        v[field]['m_PersistentCalls']['m_Calls'].append(ui.url('roto1989-game://runtime/audition-'+('muted' if on else 'restored')))
        b.component(go,b.insert(inp,v))
    from title_face import add as title_face
    open_title=title_face(ui,play,quit)
    # Play is the only title control which activates the whole Options hierarchy.
    # Start its existing native AudioSource first, at the authored gain, instead
    # of dispatching the script callback halfway through those SetActive calls.
    from play_feedback import prioritize
    source=b.sf.objects[2102];t=source.read_typetree()
    require(source.type.name=='AudioSource' and b.named('UI/SoundClick').read().m_GameObject.m_PathID==t['m_GameObject']['m_PathID'] and t.get('m_audioClip',t.get('m_Resource'))=={'m_FileID':2,'m_PathID':699},'Expected stock ButtonClick source')
    events=b.existing(ui.component('UI/FirstPart/PlayB','UnityEngine.UI.Button').path_id)['m_OnClick']['m_PersistentCalls']
    events['m_Calls']=prioritize(events['m_Calls'],ui.call('Play',2102,'UnityEngine.AudioSource, UnityEngine.AudioModule',1))+[ui.url('roto1989-game://runtime/options-ready')]
    v=b.named('UI/PartVisuals');vg=v.read().m_GameObject.m_PathID;root=v.read().m_Father.m_PathID
    more,r=b.trans('1989 More Visuals',root,rect=True,layer=ui.layer,m_AnchorMin=xy(0,0),m_AnchorMax=xy(1,1),m_Pivot=xy(.5,.5));b.existing(more)['m_IsActive']=False
    # Keep the SAME native slider, caption, handle, sound and preference writer.
    # Move it on entry and put it back on exit (the parents share canvas space).
    # No FOV duplicate or six competing buttons. Preserve the rest of page one.
    slider=b.named('UI/PartVisuals/FPSSlider')
    def reparent(parent):
        c=ui.call('SetParent',slider.path_id,'UnityEngine.Transform, UnityEngine.CoreModule',2)
        c['m_Arguments'].update(m_ObjectArgument=ref(parent),m_ObjectArgumentAssemblyTypeName='UnityEngine.Transform, UnityEngine.CoreModule');return c
    def navigation(label,parent,anchor,at,width,events,*,reverse=False,receiver=None):
        template='UI/PartVisuals/Back'
        go,rt=ui.rect(label,parent,*at,width,165,anchor)
        b.existing(rt)['m_LocalScale']=dict(x=-.8 if reverse else .8,y=.4,z=1.)
        ui.render(go)
        def add(proto,values):
            row=copy.deepcopy(level.typed(proto));row.update(values);idx=b.insert(proto,row);b.component(row['m_GameObject']['m_PathID'],idx);return idx
        graphic=add(ui.component(template,'UnityEngine.UI.Image'),dict(m_GameObject=ref(go)))
        add(ui.component(template,'UnityEngine.UI.Outline'),dict(m_GameObject=ref(go)))
        button=ui.component(template,'UnityEngine.UI.Button');row=copy.deepcopy(level.typed(button));row.update(m_GameObject=ref(go),m_TargetGraphic=ref(graphic));row['m_OnClick']['m_PersistentCalls']['m_Calls']=copy.deepcopy(ui.sounds)+events;b.component(go,b.insert(button,row))
        # The stock face has a painted chevron. Reserve its side of the face
        # for the arrow instead of drawing the current API underneath it. The
        # parent's mirror automatically reserves the left side on Back.
        text,tr=ui.rect(receiver or 'Caption',rt,-width*.065,0,width*.70,92);b.existing(tr)['m_LocalScale']=dict(x=-1. if reverse else 1.,y=2.,z=1.);ui.render(text)
        add(ui.component(template+'/BackT','TMPro.TextMeshProUGUI'),dict(m_GameObject=ref(text),m_text=label,m_RaycastTarget=False,m_enableAutoSizing=True,m_fontSizeMin=18.,m_enableWordWrapping=False,m_HorizontalAlignment=2,m_VerticalAlignment=512))
    # These two branches contain the foreground lettering, not the scene. Alpha
    # rather than SetActive keeps the title audio and its acknowledgement alive.
    hide={}
    for label,parent in [('title',b.named('UI/FirstPart')),('more',None)]:
        go=more if parent is None else parent.read().m_GameObject.m_PathID
        proto=next(o for o in b.sf.objects.values() if o.type.name=='CanvasGroup')
        existing=[b.sf.objects[c['component']['m_PathID']] for c in b.sf.objects[go].read_typetree()['m_Component']] if go in b.sf.objects else []
        groups=[o for o in existing if o.type.name=='CanvasGroup']
        if groups: group,=groups;idx=group.path_id
        else:
            g=copy.deepcopy(proto.read_typetree());g.update(m_GameObject=ref(go),m_Enabled=1,m_Alpha=1.,m_Interactable=True,m_BlocksRaycasts=True,m_IgnoreParentGroups=False)
            idx=b.insert(proto,g);b.component(go,idx)
        # The real button already runs in the engine. Do not send a second
        # round-trip into Unity from its own OpenURL stack to hide its lettering.
        hide[label]=ui.call('set_alpha',idx,'UnityEngine.CanvasGroup, UnityEngine.UIModule',4,0.)
        relay,_=ui.rect('1989 '+label+' show',root,0,0,1,1)
        receiver(relay,ui.call('set_alpha',idx,'UnityEngine.CanvasGroup, UnityEngine.UIModule',4,1.))
    assert open_title[-1]['m_MethodName']=='OpenURL';open_title.insert(-1,hide['title'])
    navigation('More settings',v.path_id,(1,1),(-250,-94),430,[ui.active(more,True),reparent(r),ui.active(vg,False),ui.url('roto1989-game://settings/visuals')])
    _,heading=ui.rect('Page title',r,0,-76,1250,100,anchor=(.5,1));ui.font=ui.component('UI/PartVisuals/VisualsT','TMPro.TextMeshProUGUI');ui.text('VISUALS  /  MORE SETTINGS',heading,54)
    navigation('Rendering API',r,(.5,.5),(-400,-36),750,[hide['more'],ui.url('roto1989-game://settings/render')],receiver='1989 Renderer caption')
    navigation('Back',r,(0,1),(213,-94),334,[ui.active(vg,True),reparent(v.path_id),ui.active(more,False)],reverse=True)
    return b.finish()
