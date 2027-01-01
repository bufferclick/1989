"""Use the installed manager to sign a game, read its title and change real game settings."""
import base64, io, json, os, re, subprocess, sys, time, traceback
from pathlib import Path
from PIL import Image, ImageOps
from title_readback import title_ink

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'mod-studio/ci'), str(ROOT/'optimization-lab')]
import device_studio as r
from local_game import title
from limit_label import read_limit


def run():
    p = r.COPY
    assert r.M.endswith('.rehearsal'); r.install_stock(r.APK)
    assert 'Success' in r.adb('install', r.MANAGER); r.home()
    # Independently imported rows with a real competing slot. No repeated IDs
    # or impersonation of the reviewed Performance Stats family. First enabled wins.
    from browser_readback import shadows, scene_match, visible_action, check as check_browser
    import numpy as np
    shadows(r)
    for name in ['Performance-Stats','Double-Saturation','Better-Controls']:
        f=r.OUT/(name+'.roto'); r.ui.push(f, f.name); r.add(f.name)
    r.shell('setprop','log.tag.RotoBench','DEBUG')
    r.ui.tap(r.tap_sign(3,'Install')); r.opened_game(p); title(p)
    intro = r.intro_tools(); vis = r.base.REFS/'after-visuals.png'; vbox = ((60,36,217,82),(621,24,831,72))

    def tap(x,y): intro.tap(p,x,y)
    def node(name): return r.ui.wait(lambda n:n.get('package')==p and name in (n.get('text'),n.get('content-desc')),timeout=18)
    def click(name): r.ui.tap(node(name))
    def frame(name):
        raw = r.base.snap(p); assert raw; (r.OUT/(name+'.png')).write_bytes(raw); return raw
    def visuals(label):
        tap(340,390); intro.frame(p,label+'-options',r.base.REFS/'after-play-8s.png',((815,222,941,253),(626,25,827,67)))
        time.sleep(1); tap(870,240); return intro.frame(p,label+'-visuals',vis,vbox)
    caption_errors = []; scenery_errors=[]
    def close_over_scene(name):
        # Use the actual last overlay frame and the first verified uncovered
        # game frame. The title camera keeps moving while the long UI exercise
        # runs; its pre-test pose isn't a reference for the room minutes later.
        close=node('Close');bounds=tuple(map(int,re.findall(r'\d+',close.get('bounds'))))
        raw=frame(name+'-before-close')
        with Image.open(io.BytesIO(raw)) as im:assert visible_action(np.asarray(im.convert('RGB')),bounds,light=True),'No visible Close action'
        assert r.base.foreground()==p;r.ui.tap(close);return raw
    def compare(name,overlay,uncovered):
        try:return scene_match(overlay,uncovered,title=name=='Mod Menu')
        except AssertionError as err:
            # Still collect independent renderer/cap measurements. This remains
            # a failed scenery test; don't write a passing feature receipt.
            scenery_errors.append(name);print('::error title=Game backdrop::'+name+': '+str(err),flush=True);return 0

    def read_more(file, expected_api):
        # Read the lettering, not the border/chevron. PSM 7 interprets the whole
        # button frame as part of the word. The box is for this 1440x720 AVD.
        # Verify the *whole* caption, including a transition away from Auto.
        end=time.monotonic()+16; seen=set(); last_limit=None; first_seen=False; limit_error='No game frame'
        while time.monotonic()<end:
            raw=r.base.snap(p)
            if not raw:continue
            with Image.open(io.BytesIO(raw)) as im:
                try:last_limit=read_limit(im)[0]
                except ValueError as e:
                    limit_error=str(e);continue
                if not first_seen:
                    (r.OUT/(file+'-first.png')).write_bytes(raw);first_seen=True
                (r.OUT/(file+'.png')).write_bytes(raw)
                g=im.crop((279,365,582,402)).convert('L')
            for threshold in (144,182):
                ink=g.point(lambda v:255 if v>=threshold else 0)
                if not ink.getbbox():continue
                word=ink.crop(ink.getbbox());word=ImageOps.expand(ImageOps.invert(word.resize((3*word.width,3*word.height),Image.Resampling.BICUBIC)),border=18,fill=255)
                buf=io.BytesIO();word.save(buf,'PNG')
                result=subprocess.run(['tesseract','stdin','stdout','--psm','7'],input=buf.getvalue(),capture_output=True,check=True,timeout=5,env={**os.environ,'OMP_THREAD_LIMIT':'1'})
                text=re.sub(r'[^a-z0-9]','',result.stdout.decode().casefold());seen.add(text[:100])
                if text=='renderingapi'+expected_api:return last_limit
            time.sleep(.35)
        if last_limit is None:raise AssertionError('Stock limit on More settings: '+limit_error)
        # Collect the independent cold-launch, cap, and actual graphics-device
        # observations even if OCR fails. This job still fails on unread lettering.
        caption_errors.append((file,expected_api,sorted(seen)));return last_limit

    title_frame=frame('game-title')
    with Image.open(io.BytesIO(title_frame)) as im: ink = title_ink(im)
    from menu_transition import press as measure_tap,FrameGap
    gaps=[]
    def press(*args):
        try:return measure_tap(*args)
        except FrameGap as miss:
            # Keep the strict transition failure AND collect the independent
            # visual/navigation readback. Never issue a passing receipt on a gap.
            gaps.append(args[-1]);print('::error title=Menu frame gap::'+json.dumps(dict(action=args[-1],**miss.row)),flush=True);return miss.row
    transitions={'Mod Menu':press(r,p,340,490,'open-mod-menu')}
    click('Performance Stats  ·  1.2');node('By bufferclick  ·  Version 1.2');stats=node('Settings');l,t,u,b=map(int,re.findall(r'\d+',stats.get('bounds')));transitions['Stats']=press(r,p,(l+u)//2,(t+b)//2,'open-stats'); click('Position: Lower left'); node('Position: Lower right')
    # Observe Unity's own image timestamps while a stable settings page is visible.
    # No page switches, AppOps changes, overlay redraws or screen captures contribute
    # to these samples. This checks for suspension, not "zero lag" or a phone FPS.
    pid=r.shell('pidof',p);assert re.fullmatch(r'\d+',pid)
    r.shell('logcat','-c');time.sleep(3.5)
    log=r.adb('logcat','-d','-v','raw','--pid',pid,'RotoBench:D','*:S')
    stamps=[int(s) for row in log.splitlines() if re.fullmatch(r'(?:\d{8,}\s*)+',row.strip()) for s in row.split()]
    assert r.base.foreground()==p and r.shell('pidof',p)==pid and len(stamps)>=8 and all(b>a for a,b in zip(stamps,stamps[1:])) and stamps[-1]-stamps[0]>1_500_000_000, 'Unity did not keep presenting frames behind the panel'
    node('Position: Lower right');print(f'::notice title=Frames with Mod Menu open::{len(stamps)} distinct producer timestamps spanning {(stamps[-1]-stamps[0])/1e9:.2f} s in game process {pid}.',flush=True)
    click('Colour: Ivory'); click('Frame time'); frame('performance-settings'); click('Back');node('By bufferclick  ·  Version 1.2');browser=check_browser(r,p,node,click);click('Application status');node('Needs game update · Nothing pending');click('Back');node('Performance Stats  ·  1.2')
    browser_overlay=close_over_scene('browser');uncovered,_=r.base.get_frame(p,'browser-uncovered.png',r.base.REFS/'before-play.png',r.base.TITLE);browser['sceneTiles']=compare('Mod Menu',browser_overlay,uncovered)
    print(f'::notice title=Mod Menu readback::Matched MOD MENU ink between Play/Quit ({ink}); the button opened the installed library. Stats position, colour and frame time responded.',flush=True)

    # A live setting did not invalidate the actual installation. Exercise Play,
    # not the staged file or a sign-and-cancel shortcut, and re-read Android's APK.
    path=r.shell('pm','path',p).removeprefix('package:');assert path.startswith('/data/app/')
    unchanged=r.shell('sha256sum',path).split()[0];r.home();r.click('Play installed game');r.opened_game(p);title(p)
    assert r.shell('sha256sum',path).split()[0]==unchanged

    # Independently captured stock 65° and installed 85° captions/handles (v26.13).
    # Do not read our preset label back as evidence of a change in the game.
    fov_refs={65:vis,85:ROOT/'checks/results/mod-studio/v26.13/chosen-fov.png'}
    def fov(raw):
        with Image.open(io.BytesIO(raw)) as im:
            g=im.convert('L');xs=[x for x in range(605,840) if min(g.getpixel((x,y)) for y in (267,284))>=229]
        assert 4<=len(xs)<=25 and max(xs)-min(xs)<25,'No unique stock FOV handle'
        for deg,x in ((65,648),(85,765)):
            with Image.open(fov_refs[deg]) as ref:
                if abs((min(xs)+max(xs))/2-x)<4 and r.base.labels_match(raw,ref.convert('L'),((547,205,905,253),)):return deg
        raise AssertionError('Unrecognized FOV caption/handle in stock Visuals')
    baseline=visuals('game');before_fov=fov(baseline);want_fov=before_fov
    with Image.open(io.BytesIO(baseline)) as im: original, _ = read_limit(im)
    time.sleep(1);transitions['More settings']=press(r,p,1274,64,'more-settings');assert read_more('more-auto','auto')==original
    # Select a DIFFERENT limit. Inspect the stock caption and handle after leaving
    # our page, then on a cold launch. A stored value in our own UI isn't evidence.
    fps,x=(144,1126) if original=='FPS Limit (30)' else (30,962)
    tap(x,384);time.sleep(.5);frame('before-renderer');transitions['Rendering API']=press(r,p,445,384,'renderer');node('Rendering API');
    renderer_frame=frame('renderer-over-scene')
    for name in ('Auto','OpenGL ES 3','Close'):
        assert visible_action(np.asarray(Image.open(io.BytesIO(renderer_frame)).convert('RGB')),tuple(map(int,re.findall(r'\d+',node(name).get('bounds')))),light=True),name
    click('OpenGL ES 3')
    node('Selected: OpenGL ES 3');node('Selection applies on the next launch. This Unity build contains OpenGL ES shaders only. Vulkan needs a Vulkan-enabled game build; signing this APK again cannot add it.')
    renderer_overlay=close_over_scene('renderer');assert read_more('more-gles','opengles3')==f'FPS Limit ({fps})'
    browser['rendererSceneTiles']=compare('Rendering API',renderer_overlay,(r.OUT/'more-gles-first.png').read_bytes())
    tap(135,64)
    def verify(raw):
        with Image.open(io.BytesIO(raw)) as im: assert read_limit(im)[0]==f'FPS Limit ({fps})'
        assert fov(raw)==want_fov
    verify(intro.frame(p,'back-to-visuals',vis,vbox))
    # Leave Visuals normally to let the game's options writer save its settings.
    tap(130,65); intro.frame(p,'saved-options',r.base.REFS/'after-play-8s.png',((815,222,941,253),(626,25,827,67)))
    previous_pid=r.shell('pidof',p);assert re.fullmatch(r'\d+',previous_pid)
    r.shell('input','keyevent','KEYCODE_HOME'); time.sleep(1.5); r.shell('logcat','-c')
    for tag in ('Unity','EGL_emulation','RotoGraphics'):r.shell('setprop','log.tag.'+tag,'VERBOSE')
    r.base.start(p,r.STATS_ACTIVITY); title(p);assert r.shell('pidof',p)!=previous_pid,'The game did not restart'
    # Invoke a real Unity title action so the host can also read its existing
    # draw context, if this engine dispatches the action on its rendering thread.
    tap(340,490);node('Mod Menu');click('Close');title(p)
    # Read startup immediately: later UIAutomator and renderer activity can evict
    # initialization messages. Keep FPS/FOV readback independent of this result.
    from renderer_readback import check as graphics_device
    try:device=graphics_device(r,p)
    except (ValueError,AssertionError) as exc:device=exc
    verify(visuals('cold'))
    print(f'::notice title=Installed FPS limit::{original} → {fps}. FOV {before_fov}° → {want_fov}°. Matched both stock captions and handles after Back and a cold launch; not measured frame rate.',flush=True)
    if isinstance(device,Exception):raise device
    print('::notice title=Restarted graphics device::'+device[:180],flush=True)
    (r.OUT/'menu-transitions.json').write_text(json.dumps(transitions,indent=2)+'\n')
    assert not caption_errors,('Unverified selected renderer caption',caption_errors)
    assert not scenery_errors,('No matching room detail',scenery_errors)
    result=dict(browserDetailBack=True,browser=browser,unchangedPlay=unchanged,unchangedStatus=True,transitions=transitions,captions=['Auto','OpenGL ES 3'],coldGles3=True,inactiveFov=before_fov,fpsLimits=[original,f'FPS Limit ({fps})'],openFrames=len(stamps),edition=r.EDITION,source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']))
    (r.OUT/'tested-feature.json').write_text(json.dumps(result,indent=2)+'\n')
    assert not gaps,('Menu transition did not pass',gaps)


if __name__=='__main__':
    try: run()
    except Exception:
        print('::error title=Installed settings::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-1700:]);raw=r.base.snap(r.COPY)
        if raw:
            (r.OUT/'stopped-menu.png').write_bytes(raw)
            im=Image.open(io.BytesIO(raw)).convert('L');im.thumbnail((384,192));b=io.BytesIO();im.save(b,'JPEG',quality=43);s=base64.b64encode(b.getvalue()).decode()
            for i in range(0,len(s),2500):print('::notice title=Stopped game frame::'+str(i)+' '+s[i:i+2500])
        print('::notice title=Game host messages::'+r.adb('logcat','-d','-t','500','-s','Unity:E','AndroidRuntime:E','ActivityTaskManager:I','*:S')[-2500:]);raise
