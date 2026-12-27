"""Use the installed manager to sign a game and test the actual title and Visuals routes."""
import base64,io,json,os,sys,time,traceback,zipfile,subprocess
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'mod-studio/ci'))
import device_studio as r
from local_game import title

def run():
    p=r.COPY;assert r.M.endswith('.rehearsal');r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home()
    for name in ['Performance-Stats','Double-Saturation','Better-Controls']:
        f=r.OUT/(name+'.roto');r.ui.push(f,f.name);r.add(f.name)
    r.ui.tap(r.tap_sign(3,'Install'));r.opened_game(p);title(p)
    def tap(x,y):r.shell('input','tap',str(x),str(y))
    def node(name):return r.ui.wait(lambda n:n.get('package')==p and name in (n.get('text'),n.get('content-desc')),timeout=15)
    def click(name):r.ui.tap(node(name))
    def frame(name):raw=r.base.snap(p);assert raw;(r.OUT/(name+'.png')).write_bytes(raw)
    frame('game-title');tap(340,490);click('Performance Stats  ·  1.2');click('Position: Lower left');node('Position: Lower right');click('Colour: Ivory');click('Frame time');frame('performance-settings');click('Back');click('Close');title(p)
    print('::notice title=Mod Menu readback::The title button opened the game-local mod list. Performance Stats position, colour and frame time controls responded.',flush=True)
    intro=r.intro_tools();tap(340,390);intro.frame(p,'game-options',r.base.REFS/'after-play-8s.png',((815,222,941,253),(626,25,827,67)));tap(870,240);intro.frame(p,'game-visuals',r.base.REFS/'after-visuals.png',((60,36,217,82),(621,24,831,72)))
    time.sleep(1.3);tap(720,674);end=time.monotonic()+30;words=''
    while time.monotonic()<end:
        raw=r.base.snap(p)
        if raw:
            words=subprocess.run(['tesseract','stdin','stdout','--psm','11'],input=raw,capture_output=True,timeout=8).stdout.decode(errors='replace')
            if 'FPS' in words and ('144' in words or '120' in words) and 'API' in words:break
        time.sleep(.5)
    else:raise AssertionError('Did not reach the numeric FPS / renderer page: '+words[:600])
    frame('more-settings');tap(720,498);node('Rendering API');click('Close');time.sleep(1);tap(720,659);intro.frame(p,'back-to-visuals',r.base.REFS/'after-visuals.png',((60,36,217,82),(621,24,831,72)))
    print('::notice title=Installed settings pages::Signed title → Mod Menu → live Performance Stats settings; Visuals → More settings → Rendering API → Back.',flush=True)
if __name__=='__main__':
    try:run()
    except Exception:
        print('::error title=Installed settings::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-1700:]);raw=r.base.snap(r.COPY)
        if raw:
            im=Image.open(io.BytesIO(raw)).convert('L');im.thumbnail((384,192));b=io.BytesIO();im.save(b,'JPEG',quality=43);s=base64.b64encode(b.getvalue()).decode()
            for i in range(0,len(s),2500):print('::notice title=Stopped game frame::'+str(i)+' '+s[i:i+2500])
        print('::notice title=Game host messages::'+r.adb('logcat','-d','-t','500','-s','Unity:E','AndroidRuntime:E','ActivityTaskManager:I','*:S')[-2500:]);raise
