"""Set a non-default FOV via the game UI. Read its actual slider again after a package update."""
import io,re,time,statistics,shutil,subprocess
from PIL import Image,ImageChops,ImageFilter,ImageOps
import device_test as d

def visual(pkg,shot,relaunch,activity,change=False,*,stay_in_game=False):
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
    tap(130,65);d.get_frame(pkg,shot+'-back-to-options.png',d.REFS/'after-play-8s.png',((815,222,941,253),(626,25,827,67)))
    if not stay_in_game:d.shell('input','keyevent','KEYCODE_HOME');time.sleep(2)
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
        # Try the un-thresholded glyphs first: on small monospace text a hard
        # threshold can erase the middle stem of “m”. Require the unit itself;
        # a plausible number suffixed “ns” is not a millisecond reading.
        raw=im.crop((9,im.height-40,222,im.height-8))
        high=ImageChops.subtract(raw,raw.filter(ImageFilter.MedianFilter(13)))
        crops=[ImageOps.invert(ImageOps.autocontrast(high)),ImageOps.invert(ImageOps.autocontrast(raw)),high.point(lambda v:0 if v>25 else 255)]
        matched=False
        for tile in crops:
            tile=ImageOps.expand(tile.resize((tile.width*5,tile.height*5),Image.Resampling.LANCZOS),border=20,fill=255)
            buf=io.BytesIO();tile.save(buf,'PNG')
            out=subprocess.run(['tesseract','stdin','stdout','--psm','7'],input=buf.getvalue(),capture_output=True,timeout=8,check=True)
            text=out.stdout.decode(errors='replace').strip();attempts.append(text[:60]);m=re.search(r'(?<![\d.])(\d+(?:\.\d{1,2})?)\s*FPS\s*[^0-9]*?(\d+\.\d)\s*ms\b',text,re.I)
            if not m:continue
            f,t=map(float,m.groups());precision=.0051 if '.' in m[1] else .51;matched=f>0 and t>0 and abs(f*t-1000)<t*precision+f*.051+1
            if matched:readings.append((f,t));(d.OUT/shot).write_bytes(b);break
        if not matched and not readings:(d.OUT/('unread-'+shot)).write_bytes(b)
        time.sleep(.8)
    if len(set(readings))<2:
        diag=d.adb('logcat','-d','-s','RotoFrameStats:I','*:S')
        raise AssertionError(('No changing displayed FPS/frame time',readings,attempts[-6:],diag[-1200:]))
    return readings


def battery_display(pkg):
    """Two controlled emulator values, not measurements of a phone's temperature."""
    assert d.shell('getprop','ro.kernel.qemu')=='1'
    try:
        for value in (316,357):
            d.shell('dumpsys','battery','set','temp',str(value));want=f'{value/10:.1f}';end=time.monotonic()+22;attempts=[]
            while time.monotonic()<end:
                data=d.snap(pkg);assert data
                im=Image.open(io.BytesIO(data)).convert('L');assert im.size==(1440,720)
                # The API-34 fixture at its default font fits the right-hand
                # bottom strip. Include the descent of the actual OS reading.
                tile=im.crop((im.width-420,im.height-34,im.width-6,im.height));tile=ImageOps.invert(ImageOps.autocontrast(tile));buf=io.BytesIO();tile.resize((tile.width*4,tile.height*4),Image.Resampling.LANCZOS).save(buf,'PNG')
                text=subprocess.run(['tesseract','stdin','stdout','--psm','7'],input=buf.getvalue(),capture_output=True,check=True,timeout=8).stdout.decode().strip();attempts.append(text)
                if want in text and 'batter' in text.lower() and 'thermal' in text.lower():
                    (d.OUT/('heat-'+str(value)+'.png')).write_bytes(data);break
                time.sleep(.4)
            else:raise AssertionError(('Battery reading did not follow the OS',want,attempts[-4:]))
        return [31.6,35.7]
    finally:d.shell('dumpsys','battery','reset')
