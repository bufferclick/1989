"""Set a non-default FOV via the game UI. Read its actual slider again after a package update."""
import io,re,time,statistics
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
    def knob(b):
        im=Image.open(io.BytesIO(b)).convert('RGB');xs=[x for x in range(605,840) if min(im.getpixel((x,267)))>=229 and min(im.getpixel((x,284)))>=229];assert 4<=len(xs)<=25,('FOV knob not found',xs);return int(statistics.median(xs))
    old=knob(frame(shot+'-before'))
    if change:tap(770,276);time.sleep(1)
    after=knob(frame(shot));assert not change or after-old>=75,('FOV did not move',old,after)
    tap(130,65);time.sleep(1);d.shell('input','keyevent','KEYCODE_HOME');time.sleep(2)
    return dict(before=old,after=after,screen=shot+'.png')

def meter(pkg,ui,screen):
    readings=[];end=time.monotonic()+35
    while time.monotonic()<end and len(set(readings))<3:
        for n in ui.tree():
            m=re.fullmatch(r'([0-9]+[.][0-9]) FPS · ([0-9]+[.][0-9]) ms',n.get('text',''))
            if n.get('package')!=pkg or not m:continue
            f,t=map(float,m.groups());assert f>0 and t>0 and abs(f*t-1000)<max(15,t*.06);readings.append((f,t));break
        time.sleep(.75)
    assert len(set(readings))>=2,('No changing in-game FPS/frame time',readings);screen('performance-stats.png');return readings
