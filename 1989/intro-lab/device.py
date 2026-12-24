"""Exercise cold launch AND the real pause/confirm restart in one Unity process, with stock as control."""
import base64,io,json,os,re,shutil,subprocess,sys,time,traceback
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'title-build/ci'),str(ROOT/'mod-studio/tools'),str(ROOT/'wake-lab')]
import device_test as d
from catalog_pages import SPECS
from compare_video import get_ffmpeg_exe
from landmarks import analyze_intro
from read_wake import verify_clips

TMP=Path(os.environ['RUNNER_TEMP']);OUT=TMP/'intro-comparison';REF=d.REFS.parent
HUD=REF/'catalog-pages/after-tips-50.png';PAUSE=REF/'file-desk/gear-6-ui.png'
STICK=((32,32,94,92),(136,96,194,228));OPTIONS=((644,51,804,100),(884,470,1011,514))

def notice(title,r):print('::notice title='+title+'::'+json.dumps(r,separators=(',',':')),flush=True)
def tap(pkg,x,y):assert d.foreground()==pkg;d.shell('input','tap',str(x),str(y))
def frame(pkg,n,ref,boxes):return d.get_frame(pkg,n+'.png',ref,boxes)[0]

def start_to_tips(pkg,label):
    time.sleep(3);tap(pkg,340,390);frame(pkg,label+'-options',d.REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)));time.sleep(1.1);tap(pkg,1280,657)
    path,boxes,point=SPECS['tips'];frame(pkg,label+'-tips',path,boxes);time.sleep(1);return point

def yes(pkg,label):
    frame(pkg,label+'-pause',PAUSE,OPTIONS);tap(pkg,721,493);time.sleep(1.5)
    b=d.snap(pkg);assert b;f=OUT/(label+'-confirm.png');f.write_bytes(b)
    # Read the actual confirmation, never relaunch or simulate a fresh process in lieu of Restart.
    image=Image.open(io.BytesIO(b)).convert('L').point(lambda x:0 if x>=196 else 255);image.save(TMP/'confirm.png')
    if not shutil.which('tesseract'):return (618,380)
    txt=subprocess.check_output(['tesseract',str(TMP/'confirm.png'),'stdout','--psm','11','tsv'],text=True,stderr=subprocess.DEVNULL)
    words=[line.split('\t') for line in txt.splitlines()[1:]]
    hits=[a for a in words if len(a)==12 and a[11].strip(' ._-').lower()=='yes']
    if len(hits)==1:
        x,y,w,h=map(int,hits[0][6:10]);return x+w//2,y+h//2
    # Pinned 1440x720 layout: the left, Yes button. The subsequent recorded Day 1 and HUD
    # (and unchanged pid) are the acceptance check, not this coordinate or a screenshot alone.
    return (618,380)

def signals(pid):
    text=d.adb('logcat','-d','-v','epoch','--pid',pid,'Unity:I','*:S',timeout=30)
    return [(float(m[1]),m[2]) for m in re.finditer(r'(?m)^\s*(\d+\.\d+)\s+[^\n]*?\bUnity\s*:\s*1989 intro: (control tick|load tick|loaded|control|day)\s*$',text)]

def resume_roundtrip(pkg,label,pid):
    # The game can hide/show its HUD for reasons other than a new intro. Resuming must
    # neither boost the game nor write the handoff clock a second time.
    before=signals(pid);tap(pkg,945,493);time.sleep(1.5);frame(pkg,label+'-resumed',HUD,STICK)
    tap(pkg,63,60);frame(pkg,label+'-reopened',PAUSE,OPTIONS)
    assert d.shell('pidof',pkg)==pid
    after=signals(pid);edges=lambda items:[(t,v) for t,v in items if v in ('loaded','day','control')]
    assert edges(before)==edges(after) and any(v=='control' for _,v in before), 'HUD reactivation changed the intro clock'
    return True

def run_take(pkg,label,point,pid,*,observe_ticks=False):
    remote='/sdcard/'+label+'.mp4'; raw=TMP/(label+'-raw.mp4');vid=OUT/(label+'.mp4'); d.shell('logcat','-c')
    proc=subprocess.Popen(['adb','shell','screenrecord','--size','720x360','--bit-rate','1800000','--time-limit','135',remote]);time.sleep(1.4)
    try:
        tap(pkg,*point);t=time.monotonic();time.sleep(3)
        frame(pkg,label+'-hud',HUD,STICK);matched=round(time.monotonic()-t,2);time.sleep(5.2)
        if observe_ticks:
            # The paired lab (never the ordinary player) emits three scaled-time
            # ticks at the HUD. A slow emulator can take >5.2 wall seconds. Keep
            # recording the same foreground game; never invent or duplicate a tick.
            deadline=time.monotonic()+18
            while sum(v=='control tick' for _,v in signals(pid))<3 and time.monotonic()<deadline:
                time.sleep(.6)
    finally:
        rec=d.shell('pidof','screenrecord');
        if re.fullmatch(r'\d+',rec):d.shell('kill','-2',rec)
        proc.wait(timeout=25);d.adb('pull',remote,raw,timeout=90);d.shell('rm',remote)
    assert d.shell('pidof',pkg)==pid and d.foreground()==pkg,'Run restarted the app process'
    ev=signals(pid);notice(label+' signals',ev)
    subprocess.run([get_ffmpeg_exe(),'-y','-loglevel','error','-i',str(raw),'-an','-vf','fps=15','-c:v','libx264','-preset','veryfast','-crf','26','-movflags','+faststart',str(vid)],check=True)
    tap(pkg,63,60);frame(pkg,label+'-gear',PAUSE,OPTIONS)
    phases={k:[t for t,v in ev if v==k] for k in ('loaded','day','control')}
    # A fresh Unity scene usually emits loaded; an in-place day-one restart can re-arm at day.
    # Require actual entry -> handoff, not an Options/HUD screenshot from an old run.
    start=min(phases['loaded'] or phases['day']) if phases['day'] else None
    elapsed=round(min(phases['control'])-start,3) if start is not None and phases['control'] else None
    r=dict(secondsEntryToControl=elapsed,pid=pid,initiatedBy=list(point),matchedHUDSeconds=matched,foreground=pkg,afterGear=label+'-gear.png',recording=vid.name,**analyze_intro(vid,REF/'catalog-pages/after-tips-15.png'),signals=ev,gearResponded=True);notice(label+' timing',r);return r

def run():
    OUT.mkdir();d.OUT=OUT;stock=TMP/'granny-legacy-v1.3.3.apk';candidate=TMP/'intro-test.apk';d.install_stock(stock)
    results={};pkg=d.COPY
    # Same authored lifecycle witnesses in both conditions. The reference sets NO clock at all;
    # stock remains installed separately. Do not uninstall or start an activity between takes.
    for label,build in [('scoped',candidate),('stock',TMP/'stock-observer.apk')]:
        c=d.identity(build);assert c['package']==pkg and c['signerSha256']!=[d.CERT];verify_clips(stock,build,False)
        if label=='stock':assert 'Success' in d.adb('uninstall',pkg)
        assert 'Success' in d.adb('install',build,timeout=180)
        d.title(pkg,label+'-title.png');pid=d.shell('pidof',pkg);assert re.fullmatch(r'\d+',pid)
        results[label]={};results[label]['fresh']=run_take(pkg,label+'-fresh',start_to_tips(pkg,label),pid,observe_ticks=True)
        results[label]['resumeKeptClock']=resume_roundtrip(pkg,label,pid)
        results[label]['restart']=run_take(pkg,label+'-restart',yes(pkg,label),pid,observe_ticks=True)
    for route in ('fresh','restart'):
        for label in ('stock','scoped'):
            r=results[label][route];clocks={k:[t for t,v in r['signals'] if v==k] for k in ('loaded','day','control','load tick','control tick')}
            assert all(clocks.values()) and min(clocks['loaded'])<=min(clocks['day'])<=min(clocks['control']),clocks
            def interval(k):
                ticks=clocks[k];assert len(ticks)==3,ticks;return round(ticks[-1]-ticks[-2],3)
            r.update(secondsLoadedToControl=round(min(clocks['control'])-min(clocks['loaded']),3),secondsDayActiveToControl=round(min(clocks['control'])-min(clocks['day']),3),introFourScaledSeconds=interval('load tick'),playTwoScaledSeconds=interval('control tick'))
            notice(label+' '+route+' clock measurements', {k:v for k,v in r.items() if k.endswith(('Control','ScaledSeconds'))})
        r=results['scoped'][route];stock_r=results['stock'][route]
        for phase in ('secondsLoadedToControl','secondsDayActiveToControl'):assert 0<r[phase]<.8*stock_r[phase],('No material '+route+' improvement',phase,r[phase],stock_r[phase])
        assert r['introFourScaledSeconds']<.65*stock_r['introFourScaledSeconds'],'Clock was not accelerated during the intro'
        # This translated player can miss frames / hit maximumDeltaTime. Don't equate scaled
        # seconds with emulator wall seconds: compare identical independent probes at the HUD.
        assert 1.55<r['playTwoScaledSeconds']<6 and .47<r['playTwoScaledSeconds']/stock_r['playTwoScaledSeconds']<2.15,'Clock did not return to normal gameplay'
    (OUT/'results.json').write_text(json.dumps(dict(run=os.environ['GITHUB_RUN_ID'],source=os.environ['GITHUB_SHA'],results=results),indent=2)+'\n')

if __name__=='__main__':
    try:run()
    except Exception:
        print('::error title=Intro device::'+(' | '.join(traceback.format_exc(limit=6).splitlines())[-3000:]).replace('%','%25'),flush=True)
        pkg=d.foreground()
        if pkg in (d.COPY,d.GAME):
            pid=d.shell('pidof',pkg);notice('Last clock events',signals(pid));log=d.adb('logcat','-d','--pid',pid,'Unity:W','*:S');print('::warning title=Game diagnostics::'+' | '.join(log.splitlines()[-12:])[:2500],flush=True)
            b=d.snap(pkg)
            if b:
                im=Image.open(io.BytesIO(b));im.thumbnail((460,230));dest=io.BytesIO();im.convert('RGB').save(dest,'JPEG',quality=65);payload=base64.b64encode(dest.getvalue()).decode();
                for i in range(0,len(payload),2700):print('::notice title=Intro frame::'+str(i)+' '+payload[i:i+2700])
        raise
