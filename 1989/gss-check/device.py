"""Play five paired GSS selections on one installed rehearsal. Measure the
navigation actors rather than their requested Transforms or the Options labels.
"""
import io,json,math,os,re,sys,time,traceback
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/d) for d in ('spawn-build','mod-studio/ci','optimization-lab')]
from import_test import options,game_node,pair,read_installed
import device_studio as r
from local_game import title,shop,award,leave_for_cold
from shop_probe import build as wallet
from on_device import panel,handle_and_end
from measurement import PANELS,FirstStop,position


def toggles(frame,reference):
    # Find checked and unchecked boxes in Unlockables at the fixed test viewport.
    # Use the signed game's own checkbox faces, not all bright patches of wall.
    gray=np.array(frame.convert('L'));src=np.array(reference.convert('L'));assert gray.shape==src.shape==(720,1440)
    x,y,w,h=15,370,910,294;roi=gray[y:y+h,x:x+w];pts=[]
    for checked,px in [(True,331),(False,476)]:
        t=src[159-16:159+17,px-16:px+17];scores=cv2.matchTemplate(roi,t,cv2.TM_CCOEFF_NORMED)
        while True:
            _,best,_,(u,v)=cv2.minMaxLoc(scores)
            if best<.88:break
            p=(x+u+16,y+v+16);pts.append((p,checked,best));scores[max(0,v-15):v+16,max(0,u-15):u+16]=-1
    kept=[]
    for p,on,score in sorted(pts,key=lambda v:-v[-1]):
        if not any(math.dist(p,old)<12 for old,_ in kept):kept.append((p,on))
    return kept


def frame():
    raw=r.base.snap(r.COPY);assert raw,'Signed game left foreground'
    with Image.open(io.BytesIO(raw)) as src:assert src.size==(1440,720);return src.convert('RGB')


def check():
    p=r.COPY;assert r.M=='app.buffer.n1989.player.rehearsal' and r.shell('getprop','ro.kernel.qemu')=='1'
    r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home()
    for f in (wallet(r.D),ROOT/'mods/Granny-Spawn-Selector.roto'):r.ui.push(f,f.name);r.add(f.name)
    r.ui.tap(r.tap_sign(2,'Install'));r.opened_game(p);title(p);info=r.identity(r.installed_copy(p));intro=r.intro_tools()
    def cold():
        old=r.shell('pidof',p);leave_for_cold(r,p);r.base.start(p,r.STATS_ACTIVITY);title(p);assert r.shell('pidof',p)!=old
    def matched_options(label):return intro.frame(p,label,r.base.REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)))
    intro.tap(p,340,390);matched_options('paired-locked-options');locked=frame();old=toggles(locked,locked);cold()
    shop(p,'paired-before-shop',0);award(p);shop(p,'paired-real-purchase',1000,buy=True)
    last=pair(0,0);report=[]
    for trial,(g,q) in enumerate([(2,0),(2,3),(1,3),(0,1),(3,2)]):
        name=f'paired-{trial+1}';pid=r.shell('pidof',p);assert re.fullmatch(r'\d+',pid)
        preset=options(intro,name,True);choices=pair(g,q)
        for item in last:game_node(item+', selected')
        for i,target in enumerate(choices):
            other=(last if i==0 else choices)[1-i]
            v=r.ui.wait(lambda n:n.get('package')==p and n.get('content-desc') in (target,target+', selected'))
            if v.get('content-desc')==target:r.ui.tap(v)
            game_node(target+', selected');game_node(other+', selected')
        r.screen(name+'-choice.png');r.ui.tap(game_node('Close'));matched_options(name+'-options-again');im=frame();assert handle_and_end(im.convert('L'),434,1119)[0]==preset
        # A single local purchase introduced exactly one new stock option. If
        # that observation is ambiguous, do not tap a guessed toggle or set prefs.
        def new_boxes(view):return [(xy,on) for xy,on in toggles(view,locked) if all(math.dist(xy,a)>12 for a,_ in old)]
        boxes=new_boxes(im);assert len(boxes)==1,('Expected the newly purchased Grandpa option',old,boxes)
        xy,on=boxes[0]
        if not on:
            intro.tap(p,*xy);end=time.monotonic()+8
            while time.monotonic()<end:
                boxes=new_boxes(frame())
                if len(boxes)==1 and math.dist(xy,boxes[0][0])<3 and boxes[0][1]:break
            else:raise AssertionError('Grandpa option did not check')
        from opponent import granny_on
        assert granny_on(frame()),'Both actors must be enabled in Options'
        intro.tap(p,1280,657);ref,regions,point=intro.SPECS['tips'];intro.frame(p,name+'-tips',ref,regions);time.sleep(.9);intro.tap(p,*point)
        tracks={a:FirstStop(a) for a in PANELS};end=time.monotonic()+85;prev=None
        while time.monotonic()<end and any(len(t.matched)<2 for t in tracks.values()):
            raw=r.base.snap(p);assert raw and r.shell('pidof',p)==pid
            if raw==prev:continue
            prev=raw
            with Image.open(io.BytesIO(raw)) as src:im=src.convert('RGB')
            for actor,t in tracks.items():
                if len(t.matched)>=2:continue
                top,front=PANELS[actor];t.observe(position(panel(im,top),panel(im,front)))
                if len(t.matched)==2:(r.OUT/(name+'-'+actor+'.png')).write_bytes(raw)
        measured={a:dict(index=t.index,points=t.matched,firstSeen=t.seen) for a,t in tracks.items()};print('::notice title=Paired agent measurement::'+json.dumps(dict(choices=choices,measured=measured)),flush=True)
        assert [tracks[a].index if len(tracks[a].matched)==2 else None for a in PANELS]==[g,q],('Wrong first settled pair',choices,measured)
        intro.frame(p,name+'-hud',intro.HUD,intro.STICK);intro.tap(p,63,60);intro.frame(p,name+'-pause',intro.PAUSE,intro.OPTIONS)
        report.append(dict(choices=choices,measured=measured,pid=int(pid),grandpaCheckbox=xy));last=choices
        if trial!=4:cold()
    # The fixture altered only the GSS-only layout, never the ordinary off
    # layout. Re-sign OFF, then check the actual installed directory and Options.
    r.home();r.click('Granny Spawn Selector, By bufferclick, In use');r.click('Turn off');r.ui.tap(r.tap_sign(1,'Update'));r.opened_game(p);title(p)
    off=read_installed(False,builtins=True);assert off['signer']==info['signerSha256'] and off['apk']!=info['sha256'];options(intro,'paired-off',False)
    result=dict(source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']),rehearsal=info['sha256'],trials=report,off=off)
    (r.OUT/'paired-spawns.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    try:check()
    except Exception:
        r.screen('paired-stopped.png');print('::error title=Paired GSS trial::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-1900:]);raise
