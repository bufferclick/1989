"""Play and Quit have their words painted into their sprite. Reuse the blank outer
edge of Play for the backing, its real Button / transition / Outline, and a small
original ink layer for the different word. Never embed pixels from the stock game.
"""
import copy
from pathlib import Path
from PIL import Image
from recipe import require
from scene import ref
from selector import xy

def add(ui,play,quit):
    bank=ui.bank;common=ui.level.title_common;path='UI/FirstPart/PlayB';image=ui.component(path,'UnityEngine.UI.Image');button=ui.component(path,'UnityEngine.UI.Button');base=ui.level.typed(image)
    orig=common.objects[base['m_Sprite']['m_PathID']];s=orig.read_typetree();rd=s['m_RD'];tex=common.objects[rd['texture']['m_PathID']]
    require(s['m_Name']=='PlayButton' and (s['m_Rect']['width'],s['m_Rect']['height'])==(512.,233.) and s['m_SpriteAtlas']==ref(0),'Expected the original unpacked Play face')
    # Nine-slice the original outside edge rather than stretching a column of
    # Play art across the whole face. Keep all four corners and the native border;
    # the center (where PLAY is painted) is replaced by our differently sized ink.
    border=copy.deepcopy(s);border['m_Name']='MOD MENU stock Play frame';border['m_Border']=dict(x=24.,y=20.,z=24.,w=20.)
    border['m_RD']['texture']={'m_FileID':base['m_Sprite']['m_FileID'],'m_PathID':tex.path_id};border_id=bank.insert(orig,border)
    # Reuse its full-rect sprite geometry at the identical texture dimensions.
    t=tex.read_typetree();ink=Image.open(Path(__file__).with_name('title-ink.png')).convert('L');require(ink.size==(512,233),'Unexpected title ink');pixels=ink.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
    t.update(m_Name='MOD MENU ink',m_Width=512,m_Height=233,m_TextureFormat=1,m_MipCount=1,m_IsReadable=False,m_CompleteImageSize=len(pixels));t['m_StreamData'].update(path='',size=0,offset=0);t['image data']=pixels
    if 'm_PlatformBlob' in t:t['m_PlatformBlob']=b''
    tid=bank.insert(tex,t);rd['texture']=ref(tid);s['m_Name']='MOD MENU lettering';sprite=bank.insert(orig,s)
    p,q=play['m_AnchoredPosition'],quit['m_AnchoredPosition'];w=play['m_SizeDelta']['x'];g,rt=ui.rect('MOD MENU',play['m_Father']['m_PathID'],p['x'],(p['y']+q['y'])/2,w,114);ui.render(g)
    # Only this exact rectangle is interactive, never the stretched decoration.
    hit=copy.deepcopy(base);hit.update(m_GameObject=ref(g),m_Sprite=ref(0),m_RaycastTarget=True);hit['m_Color']['a']=0.;bank.component(g,bank.insert(image,hit))
    frac=.07;back,_=bank.trans('Play matte',rt,rect=True,layer=ui.layer,m_AnchorMin=xy(0,0),m_AnchorMax=xy(0,1),m_Pivot=xy(0,.5),m_SizeDelta=xy(w/frac,0));ui.render(back);t=copy.deepcopy(base);t.update(m_GameObject=ref(back),m_Type=3,m_FillMethod=0,m_FillOrigin=0,m_FillAmount=frac,m_PreserveAspect=False,m_RaycastTarget=False);graphic=bank.insert(image,t);bank.component(back,graphic)
    edge,_=bank.trans('Original Play border',rt,rect=True,layer=ui.layer,m_AnchorMin=xy(0,0),m_AnchorMax=xy(1,1),m_Pivot=xy(.5,.5));ui.render(edge);t=copy.deepcopy(base);t.update(m_GameObject=ref(edge),m_Sprite=ref(border_id),m_Type=1,m_FillCenter=False,m_RaycastTarget=False);bank.component(edge,bank.insert(image,t))
    outline=ui.component(path,'UnityEngine.UI.Outline');t=copy.deepcopy(ui.level.typed(outline));t['m_GameObject']=ref(back);bank.component(back,bank.insert(outline,t))
    fg,_=bank.trans('Lettering',rt,rect=True,layer=ui.layer,m_AnchorMin=xy(0,0),m_AnchorMax=xy(1,1),m_Pivot=xy(.5,.5));ui.render(fg);t=copy.deepcopy(base);t.update(m_GameObject=ref(fg),m_Sprite=ref(sprite),m_UseSpriteMesh=False,m_PreserveAspect=False,m_RaycastTarget=False);bank.component(fg,bank.insert(image,t))
    # Play and Mod Menu each open a large UI surface. Start the actual stock
    # click at its authored volume BEFORE the OpenURL callback builds the page.
    # Don't stack a second click, turn up the music or delay the new surface.
    from play_feedback import title_cue
    t=copy.deepcopy(ui.level.typed(button));t.update(m_GameObject=ref(g),m_TargetGraphic=ref(graphic));t['m_Navigation']['m_Mode']=0
    events=t['m_OnClick']['m_PersistentCalls']
    events['m_Calls']=title_cue(events['m_Calls'],ui.call('Play',2102,'UnityEngine.AudioSource, UnityEngine.AudioModule',1))+[ui.url('roto1989-game://settings/mods')]
    bank.component(g,bank.insert(button,t))
    return events['m_Calls']
