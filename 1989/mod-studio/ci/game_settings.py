"""Set a non-default FOV via the game UI. Read its actual slider again after a package update."""
import io,re,time,statistics,shutil,subprocess
from PIL import Image,ImageChops,ImageFilter,ImageOps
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


def meter(pkg, shot):
    """Read the *displayed* numbers. Continuous updates need not let UIAutomator idle."""
    assert shutil.which('tesseract'), 'The test runner needs Tesseract; the game has no OCR dependency.'
    readings=[];attempts=[];end=time.monotonic()+40
    while time.monotonic()<end and len(set(readings))<3:
        b=d.snap(pkg)
        if not b:
            raise AssertionError('Signed game left the foreground while sampling frames')
        im=Image.open(io.BytesIO(b)).convert('L');assert im.size==(1440,720)
        # Compact 10sp text is composited at 50% alpha. Subtract the local
        # game/background colour rather than requiring an impossible pure white glyph.
        tile=im.crop((9,im.height-38,221,im.height-10));background=tile.filter(ImageFilter.MedianFilter(7))
        tile=ImageOps.expand(ImageChops.subtract(tile,background).resize((848,112)).point(lambda v:0 if v>39 else 255),border=10,fill=255)
        buf=io.BytesIO();tile.save(buf,'PNG')
        result=subprocess.run(['tesseract','stdin','stdout','--psm','7'],input=buf.getvalue(),capture_output=True,timeout=10,check=True)
        text=result.stdout.decode(errors='replace').strip();attempts.append(text[:60])
        m=re.search(r'(?<![\d.])(\d+)\s*FPS\s*[^0-9]*?(\d+\.\d)\s*ms\b',text,re.I)
        if m:
            f,t=map(float,m.groups())
            if f>0 and t>0 and abs(f*t-1000)<(t*.51+f*.051+1):
                readings.append((f,t));(d.OUT/shot).write_bytes(b)
        time.sleep(.8)
    if len(set(readings))<2:
        diag=d.adb('logcat','-d','-s','RotoFrameStats:I','*:S')
        raise AssertionError(('No changing displayed FPS/frame time',readings,attempts[-6:],diag[-1200:]))
    return readings
