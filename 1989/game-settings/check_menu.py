"""Use the installed manager to sign a game, read its title and change real game settings."""
import base64, io, os, re, subprocess, sys, time, traceback
from pathlib import Path
from PIL import Image
from title_readback import title_ink

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'mod-studio/ci'), str(ROOT/'optimization-lab')]
import device_studio as r
from local_game import title
from limit_label import read_limit


def numeric_row(raw):
    # OCR only the button row. Running multithreaded full-screen OCR alongside the
    # emulator sometimes exhausted its timeout without ever examining a result.
    with Image.open(io.BytesIO(raw)) as im:
        row = im.crop((218, 254, 1216, 348)).convert('L')
    b = io.BytesIO(); row.save(b, 'PNG')
    words = subprocess.run(['tesseract','stdin','stdout','--psm','6'], input=b.getvalue(),
                           capture_output=True, check=True, timeout=5, env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout.decode()
    return 'FPS' in words and '30' in words and ('120' in words or '144' in words)


def run():
    p = r.COPY
    assert r.M.endswith('.rehearsal'); r.install_stock(r.APK)
    assert 'Success' in r.adb('install', r.MANAGER); r.home()
    for name in ['Performance-Stats','Double-Saturation','Better-Controls']:
        f=r.OUT/(name+'.roto'); r.ui.push(f, f.name); r.add(f.name)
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
    def more():
        time.sleep(1.3); tap(720,674); end=time.monotonic()+30
        while time.monotonic()<end:
            raw = r.base.snap(p)
            if raw:
                try:
                    if numeric_row(raw):
                        (r.OUT/'more-settings.png').write_bytes(raw); return
                except subprocess.TimeoutExpired:
                    pass
            time.sleep(.5)
        raise AssertionError('Named FPS choices did not appear in More settings')

    with Image.open(io.BytesIO(frame('game-title'))) as im: ink = title_ink(im)
    tap(340,490); click('Performance Stats  ·  1.2'); click('Position: Lower left'); node('Position: Lower right')
    click('Colour: Ivory'); click('Frame time'); frame('performance-settings'); click('Back'); click('Close'); title(p)
    print(f'::notice title=Mod Menu readback::Matched MOD MENU ink between Play/Quit ({ink}); the button opened the installed library. Stats position, colour and frame time responded.',flush=True)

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
    baseline=visuals('game');before_fov=fov(baseline);want_fov=85 if before_fov==65 else 65
    with Image.open(io.BytesIO(baseline)) as im: original, _ = read_limit(im)
    more()
    # Select a DIFFERENT limit. Inspect the stock caption and handle after leaving
    # our page, then on a cold launch. A stored value in our own UI isn't evidence.
    fps, x = (144,1128) if original=='FPS Limit (30)' else (30,475)
    tap(x,303); time.sleep(.5); tap(842 if want_fov==85 else 598,408); time.sleep(.5); tap(720,498); node('Rendering API'); click('OpenGL ES 3')
    node('Current selection: OpenGL ES 3. Changes take effect next time the game starts.')
    click('Close'); time.sleep(1); tap(720,659)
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


if __name__=='__main__':
    try: run()
    except Exception:
        print('::error title=Installed settings::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-1700:]);raw=r.base.snap(r.COPY)
        if raw:
            im=Image.open(io.BytesIO(raw)).convert('L');im.thumbnail((384,192));b=io.BytesIO();im.save(b,'JPEG',quality=43);s=base64.b64encode(b.getvalue()).decode()
            for i in range(0,len(s),2500):print('::notice title=Stopped game frame::'+str(i)+' '+s[i:i+2500])
        print('::notice title=Game host messages::'+r.adb('logcat','-d','-t','500','-s','Unity:E','AndroidRuntime:E','ActivityTaskManager:I','*:S')[-2500:]);raise
