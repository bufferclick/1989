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
from on_device import handle_and_end
from gss import GRANDPA,ROOM_MAP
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
    raw,im=frame();preset,_=handle_and_end(im,434,1119);assert preset is not None
    if not selector:
        # Same tap that opened GSS on the enabled sign must leave the *stock
        # Options* visible, still interactive, and with the same Item Preset.
        intro.tap(pkg,1208,514)
        time.sleep(.6)
        intro.frame(pkg,label+'-no-gss',r.base.REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)))
        assert not any(n.get('package')==pkg and n.get('text')=='GSS' for n in r.ui.tree()), 'Disabled GSS still opens'
        raw,im=frame();assert handle_and_end(im,434,1119)[0]==preset
        return raw
    (r.OUT/(label+'-options.png')).write_bytes(raw);intro.tap(pkg,1208,514)
    game_node('GSS');return preset


def game_node(label):return r.ui.wait(lambda n:n.get('package')==pkg and label in (n.get('text'),n.get('content-desc')))
ROOMS=(('Basement','Living room','Bedroom','Middle floor'),tuple(label for _,label,_ in GRANDPA))
def pair(g,p):return ['Granny: '+ROOMS[0][g],'Grandpa: '+ROOMS[1][p]]

def choose(intro,index,label,previous=None):
    preset=options(intro,label,True)
    if previous is not None:
        for name in previous:game_node(name+', selected')
    picks=pair(index,(index+1)%4)
    for target in picks:
        v=r.ui.wait(lambda n:n.get('package')==pkg and n.get('content-desc') in (target,target+', selected'))
        if v.get('content-desc')==target:r.ui.tap(v)
        game_node(target+', selected')
    r.screen(label+'-selected.png');r.ui.tap(game_node('Close'))
    end=time.monotonic()+10
    while time.monotonic()<end:
        _,im=frame()
        if handle_and_end(im,434,1119)[0]==preset:return picks
        time.sleep(.2)
    raise AssertionError('GSS did not return to the original Item Preset')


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
            android_home();old=r.shell('pidof',pkg);r.shell('am','force-stop',pkg);r.base.start(pkg,r.STATS_ACTIVITY);title(label);assert r.shell('pidof',pkg)!=old
        picked=choose(intro,index,label,previous=moves[-1] if moves else pair(0,0));moves.append(picked);played.append({'stop':index+1,**play(intro,label)})
        print('::notice title=Imported selector stop::'+json.dumps(played[-1]),flush=True)
    assert len(set(tuple(p) for p in moves))==4;android_home();r.shell('am','force-stop',pkg);r.base.start(pkg,r.STATS_ACTIVITY);title('cold');options(intro,'cold',True)
    for selected in moves[-1]:game_node(selected+', selected')
    r.screen('cold-saved-rooms.png');r.ui.tap(game_node('Close'))
    r.home();r.click(row+', In use');r.click('Turn off');r.own(row+', Off')
    open_game(0,'Update','disabled');off=read_installed(False,builtins=True)
    assert on['signer']==off['signer'] and on['apk']!=off['apk']
    raw=options(intro,'disabled',False);(r.OUT/'restored-options.png').write_bytes(raw)
    restored=play(intro,'restored')
    screens={n:sha((r.OUT/(n+'.png')).read_bytes()) for n in ['cold-saved-rooms',*(f'stop-{i}-selected' for i in range(1,5))]}
    result=dict(selector="GSS",roomMap=ROOM_MAP,roomScreens=screens,coldRestored=moves[-1],stockControlTitle=True,stockControl=control,titleFocusReturns=title_returns,mod=slug,sha256=sha(pack.read_bytes()),bytes=pack.stat().st_size,source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']),host=r.M,emptyBeforeImport=True,roomSelections=moves,playedStops=played,openedPause=True,enabled=on,disabled=off,restoredPlay=restored,playerSha256=player['sha256'],playerVersion=player['versionName'],releaseCompatibility='Ordinary candidate player; separate mod imported through Files. Not a publication test.')
    (r.OUT/'standalone-mod.json').write_text(json.dumps(result,indent=2)+'\n');print('::notice title=Standalone room mod::'+json.dumps(result),flush=True)

if __name__=='__main__':
    try:run()
    except Exception:
        print('::error title=Standalone room test::'+' | '.join(traceback.format_exc(limit=8).splitlines())[-2300:],flush=True);raise
