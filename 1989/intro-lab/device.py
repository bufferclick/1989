"""Exercise cold launch AND the real pause/confirm restart in one Unity process, with stock as control."""
import base64,io,json,os,re,shutil,subprocess,sys,time,traceback
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'title-build/ci'),str(ROOT/'mod-studio/tools'),str(ROOT/'wake-lab')]
import device_test as d
from catalog_pages import SPECS
from compare_video import analyze,get_ffmpeg_exe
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

def run_take(pkg,label,point,pid):
    remote='/sdcard/'+label+'.mp4'; raw=TMP/(label+'-raw.mp4');vid=OUT/(label+'.mp4'); d.shell('logcat','-c')
    proc=subprocess.Popen(['adb','shell','screenrecord','--size','720x360','--bit-rate','1800000','--time-limit','135',remote]);time.sleep(1.4)
    try:
        tap(pkg,*point);t=time.monotonic();time.sleep(3)
        frame(pkg,label+'-hud',HUD,STICK);matched=round(time.monotonic()-t,2);time.sleep(5.2)
    finally:
        rec=d.shell('pidof','screenrecord');
        if re.fullmatch(r'\d+',rec):d.shell('kill','-2',rec)
        proc.wait(timeout=25);d.adb('pull',remote,raw,timeout=90);d.shell('rm',remote)
    assert d.shell('pidof',pkg)==pid and d.foreground()==pkg,'Run restarted the app process'
    ev=signals(pid);notice(label+' signals',ev)
    subprocess.run([get_ffmpeg_exe(),'-y','-loglevel','error','-i',str(raw),'-an','-vf','fps=15','-c:v','libx264','-preset','veryfast','-crf','26','-movflags','+faststart',str(vid)],check=True)
    tap(pkg,63,60);frame(pkg,label+'-gear',PAUSE,OPTIONS)
    r=dict(pid=pid,initiatedBy=list(point),matchedHUDSeconds=matched,foreground=pkg,afterGear=label+'-gear.png',recording=vid.name,**analyze(vid),signals=ev,gearResponded=True);notice(label+' timing',r);return r

def run():
    OUT.mkdir();d.OUT=OUT;stock=TMP/'granny-legacy-v1.3.3.apk';candidate=TMP/'intro-test.apk';d.install_stock(stock)
    c=d.identity(candidate);assert c['package']==d.COPY and c['signerSha256']!=[d.CERT];verify_clips(stock,candidate,False);assert 'Success' in d.adb('install',candidate,timeout=180)
    results={}
    for label,pkg in [('scoped',d.COPY),('stock',d.GAME)]:
        d.title(pkg,label+'-title.png');pid=d.shell('pidof',pkg);assert re.fullmatch(r'\d+',pid)
        results[label]={}; results[label]['fresh']=run_take(pkg,label+'-fresh',start_to_tips(pkg,label),pid)
        results[label]['restart']=run_take(pkg,label+'-restart',yes(pkg,label),pid)
    for route in ('fresh','restart'):
        r=results['scoped'][route];assert r['secondsDayToHUD']<.8*results['stock'][route]['secondsDayToHUD'], 'No material '+route+' handoff improvement'
        clocks={k:[t for t,v in r['signals'] if v==k] for k in ('loaded','day','control','load tick','control tick')};assert all(clocks.values()),clocks
        assert min(clocks['loaded'])<=min(clocks['day'])<min(clocks['control']),clocks
        ct=clocks['control tick'];assert len(ct)==3 and 1.6<ct[2]-ct[1]<2.6, 'Normal 2 scaled seconds not observed after '+route
        lt=clocks['load tick'];assert len(lt)>=3 and lt[2]-lt[1]<2., 'Loaded scene clock did not accelerate'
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
