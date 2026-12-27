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
    ui.control('MOD MENU',play['m_Father']['m_PathID'],at['x'],(at['y']+q['y'])/2,play['m_SizeDelta']['x'],114,[ui.url('roto1989-game://settings/mods')],65,title=True)
    v=b.named('UI/PartVisuals');vg=v.read().m_GameObject.m_PathID;root=v.read().m_Father.m_PathID
    more,r=b.trans('1989 More Visuals',root,rect=True,layer=ui.layer,m_AnchorMin=xy(0,0),m_AnchorMax=xy(1,1),m_Pivot=xy(.5,.5));b.existing(more)['m_IsActive']=False
    ui.control('More settings',v.path_id,0,75,416,88,[ui.active(vg,False),ui.active(more,True)],44,anchor=(.5,0))
    _,heading=ui.rect('Page title',r,0,360,1250,100);ui.text('VISUALS  /  MORE SETTINGS',heading,59)
    _,label=ui.rect('Frame rate',r,0,208,840,88);ui.text('Frame rate limit',label,47)
    def preset(slider,n):return ui.call('set_value',ui.component('UI/PartVisuals/'+slider,'UnityEngine.UI.Slider').path_id,'UnityEngine.UI.Slider, UnityEngine.UI',4,float(n))
    for i,name in enumerate(('V-Sync','30 FPS','60 FPS','90 FPS','120 FPS','144 FPS')):
        # Feed the original slider. MainMenu persists and re-applies this setting across scenes.
        ui.control(name,r,(i-2.5)*245,85,220,96,[preset('FPSSlider',i)],46)
    for i,(name,slider,n) in enumerate([('FOV 65°','FOVSlider',1),('FOV 85°','FOVSlider',5)]):ui.control(name,r,(i-.5)*365,-72,325,92,[preset(slider,n)])
    ui.control('Rendering API',r,0,-208,440,94,[ui.url('roto1989-game://settings/render')]);ui.control('Back to Visuals',r,0,92,485,96,[ui.active(more,False),ui.active(vg,True)],anchor=(.5,0))
    return b.finish()
