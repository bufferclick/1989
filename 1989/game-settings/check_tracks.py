"""Installed Mod Menu → Files → sign → real Unity AudioClip readback.
Only fixture tones, no stock or user audio leaves the test device/runner.
"""
import io, json, re, subprocess, sys, time, traceback
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'mod-studio/ci'), str(ROOT/'world-settings'), str(ROOT/'optimization-lab')]
import device_studio as r
from local_game import title,shop
from music_readback import clips, source_pitches, tone, verify
from settings_controls import game_control
from opponent import MUSIC, GRANNY, checked


def run(*,playback=False):
    manager,p=r.M,r.COPY;assert manager.endswith('.rehearsal');r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home()
    for k in ['Custom-Music','Unlock-All']:
        f=r.OUT/(k+'.roto');r.ui.push(f,f.name);r.add(f.name)
    def sign(op):r.ui.tap(r.tap_sign(2,op));r.opened_game(p);title(p)
    def node(text,app=p):return r.ui.wait(lambda n:n.get('package')==app and text in (n.get('text'),n.get('content-desc')),timeout=25)
    def click(text,app=p):r.ui.tap(node(text,app))
    def open_mod(label):r.shell('input','tap','340','490');click(label+'  ·  1.0')
    def music():open_mod('Custom Music');click('Tracks and spider chase');node('Custom Music')
    def control(text, **wanted):return game_control(r,p,text,**wanted)
    def back_from_music():click('Back');click('Close');title(p)
    chosen={}
    for k,rate,ch,hz in [('title',32000,2,680),('background',44100,1,330),('chase',24000,2,990)]:
        f=r.D/(k+'.wav');chosen[k]=(rate,ch,tone(f,rate,ch,hz));r.ui.push(f,f.name)
    assert r.shell('getprop','ro.kernel.qemu')=='1'  # never operate the media volume of a phone
    measured={}
    if playback:
        pitches=source_pitches(r.APK)
        print('::notice title=Stock playback pitches::'+json.dumps(pitches),flush=True)
    def listen(label):
        if playback:
            from tone_monitor import capture
            assert r.base.foreground()==p
            # Preserve independent installed-clip / restore results even if the
            # runner lacks a functioning audio backend. Fail playback at the end.
            try:measured[label]=capture(pitches)
            except (OSError,subprocess.SubprocessError,RuntimeError,AssertionError) as error:measured[label]={'unavailable':str(error)}
            assert r.base.foreground()==p
            print('::notice title=Emulator output spectrum::'+label+' '+json.dumps(measured[label]),flush=True)
            if not measured[label].get('audible'):
                pid=r.shell('pidof',p);assert re.fullmatch(r'\d+',pid)
                players=[s for s in r.shell('dumpsys','audio').splitlines() if re.search(r'/'+pid+r'\b',s) and 'state:' in s]
                states=sorted(set(m[1] for s in players if (m:=re.search(r'\bstate:\s*([a-zA-Z]+)',s))))
                print('::notice title=Guest audio diagnostics::'+json.dumps(dict(stage=label,players=states,
                      volume=r.shell('cmd','media_session','volume','--stream','3','--get')[-240:],silent=r.shell('getprop','ro.audio.silent'))),flush=True)
    def bedroom(label):
        # The normal background source is separate from room ambience and chase.
        # Use actual game checkboxes, not prefs or forced playback on a test source.
        intro=r.intro_tools();intro.tap(p,340,390);options=r.base.REFS/'after-play-8s.png'
        boxes=((1170,628,1393,687),(626,25,827,67))
        with Image.open(options) as src:ref=src.convert('L')
        intro.frame(p,label+'-options',options,boxes)
        def wait_checks(suffix,wanted):
            # A freshly pressed toggle can still be tinted. Wait for a readable
            # result of that one tap, without trusting a gray square or re-tapping.
            deadline=time.monotonic()+15;last='No matching Options page'
            while time.monotonic()<deadline:
                raw=r.base.snap(p);assert raw, 'Game left the foreground during Options'
                if r.base.labels_match(raw,ref,boxes):
                    try:
                        with Image.open(io.BytesIO(raw)) as im:state={xy:checked(im,xy) for xy in (MUSIC,GRANNY)}
                        if all(state[k]==v for k,v in wanted.items()):
                            (r.OUT/(label+suffix+'.png')).write_bytes(raw);return state
                        last=str(state)
                    except ValueError as exc:last=str(exc)
                time.sleep(.35)
            (r.OUT/(label+suffix+'-unmatched.png')).write_bytes(raw)
            raise ValueError(label+' Options: '+last)
        state=wait_checks('-before',{});wanted={}
        for xy,on in ((MUSIC,True),(GRANNY,False)):
            wanted[xy]=on
            if state[xy]!=on:
                intro.tap(p,*xy);state=wait_checks('-ready',wanted)
        assert state==wanted
        intro.tap(p,1280,657);ref,regions,point=intro.SPECS['tips'];intro.frame(p,label+'-tips',ref,regions);time.sleep(1);intro.tap(p,*point)
        intro.frame(p,label+'-hud',intro.HUD,intro.STICK);listen(label);intro.frame(p,label+'-after',intro.HUD,intro.STICK)

    def check_bedroom(label):
        try:bedroom(label)
        except (AssertionError,ValueError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
            measured[label]={'unavailable':str(exc)}
            print('::notice title=Bedroom output unavailable::'+label+': '+str(exc)[:400],flush=True)
            # Keep the installed clip and independent restore checks. A missing
            # gameplay measurement still fails the output assertion below.

    sign('Install');base=clips(r.APK)
    if playback:r.shell('cmd','media_session','volume','--stream','3','--set','10')
    listen('originalTitle')
    if playback:
        check_bedroom('originalBedroom');r.base.start(p,r.STATS_ACTIVITY);title(p)
    open_mod('Unlock All');click('Coin-shop purchases');click('Unlock missing items');node('Unlocked 50 missing items. Reopen the Shop or Inventory to see them.')
    click('Coin-shop purchases');click('Unlock missing items');node('Unlocked 12 missing items. Reopen the Shop or Inventory to see them.');click('Unlock missing items');node('Already owned. Nothing changed.');click('Back');click('Close');shop(p,'all-owned-zero-coins',0,unlocked=True)
    print('::notice title=Local unlock readback::Mod Menu added 50 missing colours, then 12 missing local purchases. Repeat added none. Shop showed the Grandpa prerequisite unlocked and still zero coins.',flush=True)
    music()
    for k in chosen:
        r.ui.tap(control('Choose '+k+' track'));r.ui.file_row(k+'.wav',return_to=p)
        control({'title':'Title menu','background':'Ordinary gameplay','chase':'Chase'}[k],checked='true')
    spider='replace current chase music with the spider chase music?';r.ui.tap(control(spider));control(spider,checked='true');back_from_music();r.home();sign('Update');verify(r.APK,r.installed_copy(p),base,chosen,True)
    print('::notice title=Installed music readback::Title, ordinary gameplay, normal/alternate Granny hunt clips and opted-in spider hunt resolved to the selected PCM through FMOD. All unrelated clips and original sample data matched stock.',flush=True)
    listen('customTitle')
    if playback:
        from click_monitor import observe as observe_clicks, passed as clicks_passed
        try:clicks=observe_clicks(r,p,base[0],title,pitches)
        except (ValueError,RuntimeError,AssertionError,OSError,subprocess.SubprocessError) as exc:
            clicks={'unavailable':str(exc)};r.base.start(p,r.STATS_ACTIVITY);title(p)
        (r.OUT/'title-cue-output.json').write_text(json.dumps(clicks,indent=2)+'\n')
        check_bedroom('customBedroom');r.base.start(p,r.STATS_ACTIVITY);title(p)
    # A cold restart/update is not evidence of ownership by itself. Check the visible
    # Shop and ask the missing-only action about both groups again in the new process.
    open_mod('Unlock All');click('Unlock missing items');node('Already owned. Nothing changed.');click('Back');click('Close');shop(p,'cold-unlock',0,unlocked=True)
    print('::notice title=Cold local ownership::Both local groups already owned after update. Grandpa prerequisite still unlocked in the game shop at zero coins.',flush=True)
    music();r.ui.tap(control('Ordinary gameplay'));control('Ordinary gameplay',checked='false');r.ui.tap(control(spider));control(spider,checked='false');back_from_music();r.home();sign('Update');verify(r.APK,r.installed_copy(p),base,{k:v for k,v in chosen.items() if k!='background'},False)
    print('::notice title=Independent restore::Turning off ordinary gameplay and spider coverage restored their stock clip metadata and audio while leaving title and regular chase custom.',flush=True)

    if playback:
        listen('retainedTitle');check_bedroom('restoredBedroom')
        (r.OUT/'music-output.json').write_text(json.dumps(measured,indent=2)+'\n')
        assert all('longest' in stats and stats['audible']>=5 for stats in measured.values()),measured
        def heard(label,key):return measured[label]['longest'][key]>=5  # ≥0.5 s continuously
        assert not heard('originalTitle','title') and heard('customTitle','title') and heard('retainedTitle','title'),measured
        assert not heard('originalBedroom','background') and heard('customBedroom','background') and not heard('restoredBedroom','background'),measured
        assert all(not heard(label,'background' if label.endswith('Title') else 'title') for label in measured),measured
        print('::notice title=Game output readback::Heard the two-note fixture signature at the title and in the ordinary Day 1 bedroom, then only at title after disabling background. No pursuit or physical speaker claim.',flush=True)
        assert clicks_passed(clicks),('Stock button sound not established at all three controls',clicks)
        print('::notice title=Title click output::Matched the stock click in Play, Mod Menu and its Close action; absent in the untapped control.',flush=True)

if __name__=='__main__':
    try:run(playback='--playback' in sys.argv[1:])
    except Exception:
        print('::error title=Music and inventory::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-2100:],flush=True);r.screen('tracks-failure.png');raise
