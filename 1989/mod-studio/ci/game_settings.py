"""Set a non-default FOV via the game UI. Read its actual slider again after a package update."""
import io,re,time,statistics,shutil,subprocess
from PIL import Image
import device_test as d

def visual(pkg,shot,relaunch,activity,change=False):
    # Reopen the installed game, without clearing data, for the first observation. Afterwards
    # the Android installer must launch the updated package before we even open its Play menu.
    if relaunch:d.start(pkg,activity)
    ref=d.REFS/'after-visuals.png';d.get_frame(pkg,shot+'-title.png',d.REFS/'before-play.png',d.TITLE);time.sleep(2)
    def tap(x,y):assert d.foreground()==pkg;d.shell('input','tap',str(x),str(y))
    tap(340,390);d.get_frame(pkg,shot+'-options.png',d.REFS/'after-play-8s.png',((815,222,941,253),(626,25,827,67)));time.sleep(.8);tap(870,240)
    frame=lambda n:d.get_frame(pkg,n+'.png',ref,((60,36,217,82),(621,24,831,72)))[0]
    def knob(b, xbounds, ys):
        im=Image.open(io.BytesIO(b)).convert('RGB')
        xs=[x for x in range(*xbounds) if all(min(im.getpixel((x,y)))>=229 for y in ys)]
        assert 4<=len(xs)<=25,('Visuals knob not found',xs)
        return int(statistics.median(xs))
    fov=lambda b:knob(b,(605,840),(267,284))
    cap=lambda b:knob(b,(900,1140),(376,391))
    initial=frame(shot+'-before');old=fov(initial);limit=cap(initial)
    assert abs(limit-cap(ref.read_bytes()))<=2,'FPS limit differs from the stock 60 position'
    if change:tap(770,276);time.sleep(1)
    result=frame(shot);after=fov(result);assert not change or after-old>=75,('FOV did not move',old,after)
    assert abs(limit-cap(result))<=2,'FOV change moved the FPS limit'
    tap(130,65);time.sleep(1);d.shell('input','keyevent','KEYCODE_HOME');time.sleep(2)
    return dict(before=old,after=after,screen=shot+'.png',fpsLimitKnob=limit)


def meter(pkg,ui,screen):
    # Continuously updating text can prevent UIAutomator's idle handshake. If needed,
    # OCR only the visible meter rectangle of this game's own displayed frame instead.
    readings=[];end=time.monotonic()+45;seen=set()
    def add(f,t):
        f,t=float(f),float(t)
        if f>0 and t>0 and abs(f*t-1000)<max(15,t*.06):
            readings.append((f,t));return True
        return False
    while time.monotonic()<end and len(set(readings))<3:
        nodes=ui.tree();matched=False
        for n in nodes:
            if n.get('package')!=pkg:continue
            text=n.get('text','');m=re.fullmatch(r'([0-9]+[.][0-9]) FPS · ([0-9]+[.][0-9]) ms',text)
            if 'FPS' in text or 'stats' in text:seen.add(text)
            if m:matched=add(*m.groups());break
        if not matched and shutil.which('tesseract'):
            b=d.snap(pkg)
            if b:
                im=Image.open(io.BytesIO(b)).convert('L');tile=im.crop((im.width-330,0,im.width,70)).resize((990,210)).point(lambda v:0 if v>197 else 255)
                buf=io.BytesIO();tile.save(buf,'PNG');s=subprocess.run(['tesseract','stdin','stdout','--psm','7'],input=buf.getvalue(),capture_output=True,timeout=10).stdout.decode(errors='replace')
                m=re.search(r'(\d+\.\d)\s*FPS\s*[^0-9]*?(\d+\.\d)\s*ms',s,re.I)
                if m:add(*m.groups())
        time.sleep(.8)
    if len(set(readings))<2:
        diag=d.adb('logcat','-d','-t','160','-s','RotoFrameStats:I','*:S')
        raise AssertionError(('No changing displayed FPS/frame time',readings,sorted(seen)[:6],diag[-1200:]))
    screen('performance-stats.png');return readings
