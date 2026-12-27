"""Import the separate .roto via Files, play a clean signed game and sign again with it off.
Use the ordinary player artifact, not a purpose-built host. Public 26.14 has no room-selector slot.
"""
import hashlib,io,json,os,re,sys,time,traceback,zipfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'mod-studio/ci'),str(ROOT/'spawn-lab')]
import device_studio as r
from title_observation import record as record_title
from on_device import handle_and_end,track_center
from selector import COMMON,author,apply_edits
from recipe import ASSET,select,stock_zip

slug='Granny-Spawn-Selector.roto';row='Granny Spawn Selector, By bufferclick';tmp=Path(os.environ['RUNNER_TEMP']);pkg=r.COPY
sha=lambda b:hashlib.sha256(b).hexdigest()

def read_installed(on, *, builtins):
    f=r.installed_copy(pkg);info=r.identity(f)
    assert info['package']==pkg and info['launcher']==r.STATS_ACTIVITY and info['signerSha256']!=[r.CERT]
    with stock_zip(r.APK) as stock,zipfile.ZipFile(f) as signed:
        original=stock.read(ASSET);real=signed.read(ASSET)
        assert all(signed.read(n)==stock.read(n) for n in stock.namelist() if re.fullmatch(r'classes\d*\.dex',n))
        details={}
        if builtins:
            from installed_rooms import verify
            details=verify(stock,original,real,on)
            verified='All logical banks match built-in menus and quiet boot'+(' plus the observer-free selector' if on else '; no selector')
        elif on:
            # Historical players had neither built-in change. Independently recreate the exact observer-free title, controller and
            # common bank, then compare Android's actual installed game, not its staged file.
            ops,_=author(stock,original,witness=False);pattern=re.compile(r'level[01]|sharedassets0\.assets')
            a,_=select(original,pattern);b,_=select(real,pattern);assert set(a)==set(b)==set(ops)=={'level0','level1',COMMON}
            for n in ops:assert bytes(apply_edits(a[n],ops[n]))==b[n],n+' differs from observer-free author output'
            verified='Three installed banks byte-exact, no observer'
        else:
            assert real==original,'Disabling the mod did not restore the stock bundle'
            verified='Entire installed bundle identical to stock'
    return dict(package=pkg,apk=info['sha256'],signer=info['signerSha256'],bundleSha256=sha(real),verified=verified,**details)

# Exact, unmodified last frame from two failed API 34 runs, not a passing
# reference. Never brighten it, tap through it, or accept it as a playable title.
STALLED_FADE = '306f848b06c07a0ab0d69b8537ea6d3f679152e6d0e22638e4cf7dc8d2eda2ac'
title_returns = []

def android_home():
    assert r.base.foreground()==pkg
    r.shell('input','keyevent','KEYCODE_HOME')
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        if r.base.foreground() in ('com.google.android.apps.nexuslauncher','com.android.launcher3'):return
        time.sleep(.25)
    raise AssertionError('Android did not return to its launcher')

def title(label):
    def normal(detect=False):
        try: result=r.base.get_frame(pkg,label+'-title.png',r.base.REFS/'before-play.png',r.base.TITLE,detect_home=detect)
        except RuntimeError:
            record_title(r,pkg,label+('-first' if detect else '-return'),False)
            raise
        if label=='enabled':record_title(r,pkg,label,True)
        return result
    try:normal(True)
    except r.base.ReturnedHome:
        r.base.start(pkg,r.STATS_ACTIVITY);normal()
    except RuntimeError:
        last=r.OUT/'last-frame.png'
        if not last.is_file():raise
        sys.path.insert(0,str(ROOT/'mod-studio/publish'));from read_game_frame import summary
        summary(last,r.base.REFS/'before-play.png')
        # One user-visible Home/return on the *same* game process for the known
        # first fade frame only. A black/wrong frame, dead process, second stall
        # or failed normal title is still a failure. Keep the unsuccessful frame.
        if title_returns or sha(last.read_bytes())!=STALLED_FADE or r.base.foreground()!=pkg:raise
        current=r.base.snap(pkg)
        if not current or sha(current)!=STALLED_FADE:raise
        pid=r.shell('pidof',pkg);assert re.fullmatch(r'[0-9]+',pid)
        (r.OUT/(label+'-stalled.png')).write_bytes(last.read_bytes());android_home()
        assert 'Status: ok' in r.adb('shell','am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000','-n',pkg+'/'+r.STATS_ACTIVITY,timeout=100)
        assert r.shell('pidof',pkg)==pid
        raw,_=normal();assert r.shell('pidof',pkg)==pid
        obs=dict(stage=label,pid=pid,stalled=STALLED_FADE,visibleTitle=sha(raw))
        title_returns.append(obs);print('::notice title=Title after Android Home and return::'+json.dumps(obs),flush=True)

def open_game(steps,action,label):
    r.ui.tap(r.tap_sign(steps,action));r.opened_game(pkg);title(label)

def frame():
    raw=r.base.snap(pkg);assert raw is not None
    im=Image.open(io.BytesIO(raw)).convert('L');assert im.size==(1440,720);return raw,im

def options(intro,label,selector):
    time.sleep(2);intro.tap(pkg,340,390)
    intro.frame(pkg,label+'-options',r.base.REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)))
    end=time.monotonic()+12
    while time.monotonic()<end:
        raw,im=frame();preset,_=handle_and_end(im,434,1119);track=track_center(im)
        if preset is not None and ((track is not None)==selector):
            if not selector:return raw,None,preset,None,None
            start,right=handle_and_end(im,track,1119)
            if start is not None and 145<=right-start<=215:return raw,track,preset,start,right
        time.sleep(.3)
    (r.OUT/(label+'-unmatched.png')).write_bytes(raw)
    raise AssertionError('Expected the stock Item Preset and '+('a separate four-stop rail' if selector else 'no extra rail'))


def choose(intro,index,label):
    _,track,preset,start,right=options(intro,label,True)
    x=round(start+(right-10-start)*index/3)
    target=right+8 if index==3 else round(start)-10 if index==0 else x
    for method in ('drag','tap'):
        if method=='drag':r.shell('input','swipe',str(round(start)),str(track),str(target),str(track),'630')
        else:intro.tap(pkg,x,track)
        end=time.monotonic()+5
        while time.monotonic()<end:
            raw,im=frame();current,_=handle_and_end(im,track,x)
            if current is not None and abs(current-x)<8:
                assert handle_and_end(im,434,1119)[0]==preset,'The stock Item Preset changed'
                # Isolate the live caption between the stock knob and the new rail, not
                # the knob itself or a legend below it. Retain lossless text for review.
                assert track-434>=65, 'Spawn control too close to Item Preset'
                cap=im.crop((975,448,1420,track-13)).point(lambda p:255 if p>=199 else 0,mode='1')
                assert cap.histogram()[-1]>=150, 'No visible selected-room caption'
                cap.save(r.OUT/(label+'-caption.png'))
                (r.OUT/(label+'-selected.png')).write_bytes(raw)
                return current
            time.sleep(.3)
    raise AssertionError('The independent selector did not reach '+label)


def play(intro,label):
    intro.tap(pkg,1280,657);ref,boxes,point=intro.SPECS['tips']
    intro.frame(pkg,label+'-tips',ref,boxes);time.sleep(1);intro.tap(pkg,*point)
    hud=intro.frame(pkg,label+'-hud',intro.HUD,intro.STICK)
    intro.tap(pkg,63,60);pause=intro.frame(pkg,label+'-pause',intro.PAUSE,intro.OPTIONS)
    return {'hudSha256':sha(hud),'pauseSha256':sha(pause)}

def run():
    player=r.identity(r.MANAGER);assert player['versionName']==r.EDITION and player['package']==r.M=='app.buffer.n1989.player'
    r.install_stock(r.APK)
    for mode in ('wifi','data'):r.shell('svc',mode,'disable')
    # Same offline AVD, stock game and ordinary launcher first. Capture the renderer and
    # lifecycle in both cases; never reinterpret a stalled title as a successful play.
    r.shell('dumpsys','SurfaceFlinger','--timestats','-enable')
    # Require a real matched stock title *before* signing or playing. The shared
    # stock launcher may retry once only after observing Android Home >12 s;
    # a wrong or black foreground game frame is never a retry or a match.
    try:
        control,_=r.base.title(r.GAME,'stock-control-title.png')
    except RuntimeError:
        record_title(r,r.GAME,'stock-control',False)
        raise
    record_title(r,r.GAME,'stock-control',True)
    control=dict(attempt=control['launchAttempt'],scores=control['originalTitleAndButtonsOverlap'],
                 sha256=sha((r.OUT/'stock-control-title.png').read_bytes()))
    r.shell('input','keyevent','KEYCODE_HOME');r.shell('am','force-stop',r.GAME)
    pack=tmp/slug;assert pack.read_bytes()==(ROOT/'mods'/slug).read_bytes()
    with zipfile.ZipFile(pack) as z:
        slot='overlay/options/granny-spawn.json';icon='overlay/library/icon.png'
        assert z.namelist()==['manifest.json',icon,slot]
        m=json.loads(z.read('manifest.json'));assert m['id']=='buffer.granny-spawn-selector' and m['creator']=='bufferclick'
        assert all(rec==dict(path=n,bytes=len(z.read(n)),sha256=sha(z.read(n))) for rec,n in zip(m['files'],[icon,slot],strict=True))
        assert json.loads(z.read(slot))=={'rooms':['basement','living-room','bedroom','middle-floor']}
    with zipfile.ZipFile(r.MANAGER) as z:
        assert 'assets/room-layouts.json' in z.namelist() and not any(p.lower().endswith(('.roto','.apk','.1989project')) for p in z.namelist())
    assert 'Success' in r.adb('install',r.MANAGER);r.home();r.own('0 mods loaded')
    r.ui.push(pack,slug);r.add(slug);r.own('1 mod loaded');r.own(row+', In use');r.screen('separate-mod-imported.png')
    open_game(1,'Install','enabled');on=read_installed(True,builtins=True);intro=r.intro_tools()
    moves=[];played=[]
    # No re-sign, data clear, camera, or observer for the four playthroughs.
    # Re-enter the same installed game's Options and actually continue at *each* stop.
    for index in (2,0,3,1):
        label=f'stop-{index+1}'
        if moves:
            # Leave the previous Pause screen normally before a fresh launcher start.
            android_home();r.base.start(pkg,r.STATS_ACTIVITY);title(label)
        x=choose(intro,index,label);moves.append([index+1,x]);played.append({'stop':index+1,**play(intro,label)})
        print('::notice title=Imported selector stop::'+json.dumps(played[-1]),flush=True)
    captions=[sha((r.OUT/f'stop-{i}-caption.png').read_bytes()) for i in (1,2,3,4)];assert len(set(captions))==4,'Caption did not change for each room'
    r.home();r.click(row+', In use');r.click('Turn off');r.own(row+', Off')
    open_game(0,'Update','disabled');off=read_installed(False,builtins=True)
    assert on['signer']==off['signer'] and on['apk']!=off['apk']
    raw,*_=options(intro,'disabled',False);(r.OUT/'restored-options.png').write_bytes(raw)
    restored=play(intro,'restored')
    result=dict(captionSha256=captions,stockControlTitle=True,stockControl=control,titleFocusReturns=title_returns,mod=slug,sha256=sha(pack.read_bytes()),bytes=pack.stat().st_size,source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']),host=r.M,emptyBeforeImport=True,handleStopAndX=moves,playedStops=played,openedPause=True,enabled=on,disabled=off,restoredPlay=restored,playerSha256=player['sha256'],playerVersion=player['versionName'],releaseCompatibility='Ordinary candidate player; separate mod imported through Files. Not a publication test.')
    (r.OUT/'standalone-mod.json').write_text(json.dumps(result,indent=2)+'\n');print('::notice title=Standalone room mod::'+json.dumps(result),flush=True)

if __name__=='__main__':
    try:run()
    except Exception:
        print('::error title=Standalone room test::'+' | '.join(traceback.format_exc(limit=8).splitlines())[-2300:],flush=True);raise
