"""Read only a failed title capture from the disposable game-upgrade AVD.
No game archive, app sandbox, auth, release asset, or game code is needed.
"""
import base64,hashlib,io,json,re,sys,time
from pathlib import Path
from PIL import Image,ImageChops,ImageStat

def summary(file,reference):
    with Image.open(file) as f: im=f.convert('RGB')
    if im.size not in ((1440,720),(720,1440)):raise ValueError('Unexpected AVD capture size')
    info={'screen':im.size,'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'averageRGB':[round(v,1) for v in ImageStat.Stat(im).mean]}
    if im.size==(1440,720):
        with Image.open(reference) as r:
            info['titleBoxLumaErrors']=[round(ImageStat.Stat(ImageChops.difference(im.crop(box).convert('L'),r.crop(box).convert('L'))).mean[0],1) for box in ((878,51,1248,225),(1103,238,1248,296),(258,348,426,432),(268,552,389,604))]
    print('::notice title=Unmatched game surface::'+json.dumps(info),flush=True)
    im.thumbnail((640,320));buf=io.BytesIO();im.save(buf,'JPEG',quality=50);b=buf.getvalue()
    if len(b)>16500:im.thumbnail((460,230));buf=io.BytesIO();im.save(buf,'JPEG',quality=50);b=buf.getvalue()
    payload=base64.b64encode(b).decode();assert len(payload)<=8*2700
    for i in range(0,len(payload),2700):print('::notice title=Upgrade capture::'+str(i)+' '+payload[i:i+2700],flush=True)


def stopped_title(r, label):
    """Best-effort diagnostic, never a replacement for the failed title assertion."""
    try:
        raw=r.base.snap(r.COPY)
        if raw is None:return  # no current game frame; don't reuse another launch's PNG
        path=r.OUT/(label+'-unmatched-title.png');path.write_bytes(raw)
        summary(path,r.base.REFS/'before-play.png')
    except Exception as err:
        print('::notice title=Title diagnostic unavailable::'+type(err).__name__,flush=True)

def loading_events(lines):
    allowed={'Loading caption attached','Loading caption revealed scene','Loading strip attached','Loading panel attached to game','Loading panel unavailable',
             'Title listener running','Native Play branch active','Native title located','Native title confirmed',
             'First native touch','Play branch signalled','Play branch ready','Fail open without Play signal'}
    return [s for s in lines if s in allowed or re.fullmatch(r'Loading caption cleared (?:scene|title|deadline|touch) \d{1,12}|Focused title output(?: \d{1,20}){3}',s)][-12:]


def handoff_state(r, first, *, installer=True, boot=None):
    """After a failed installer or cold handoff only. Don't tap, background, restart or
    change a game setting. Distinguish a stale overlay from new producer buffers.
    A live producer does not prove an interactive title (and vice versa).
    """
    try:
        if not first or not re.fullmatch(r'[1-9]\d*',first):return
        if boot not in (None,'stats','plain'):raise ValueError('Unknown startup path')
        def log(tag):return r.adb('logcat','-d','--pid',first,'-v','raw',tag,'*:S').splitlines()
        def latest():
            rows=(line.split() for line in log('RotoBench:D'))
            return max((int(word) for row in rows if all(re.fullmatch(r'\d{8,20}',n) for n in row) for word in row),default=None)
        def same():return r.base.foreground()==r.COPY and r.shell('pidof',r.COPY)==first
        def counters():
            # Only a failed session on our AVD, using unprivileged, read-only
            # ps. Do not stop the process, dump memory, or infer a native lock.
            try:
                from title_threads import threads
                if same() and r.shell('getprop','ro.kernel.qemu')=='1':
                    return threads(r.shell('ps','-AT','-o','PID,TID,STAT,TIME+,WCHAN,CMD'),first)
            except Exception:pass  # optional; retain the independent handoff/input data
            return {}
        if not same():return  # Don't attach new process observations to the previous launch.
        a=latest();before=counters();time.sleep(2)
        if not same():return
        b=latest();after=counters()
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'spawn-build'))
        from title_observation import first_dispatch
        rec=dict(sameProcess=same(),producerStamps=[a,b],threadCounters=[before,after],firstDispatch=first_dispatch(r,first),
                 loading=loading_events(log('RotoStartup:D')))
        rec['installerPid' if installer else 'coldPid']=int(first)
        title='Stopped installer session' if installer else 'Stopped plain cold session'
        if boot is not None:rec['path']=boot;title='Stopped recorded cold launch'
        print('::notice title='+title+'::'+json.dumps(rec),flush=True)
    except Exception as err:
        print('::notice title=Handoff diagnostic unavailable::'+type(err).__name__,flush=True)


if __name__=='__main__':summary(Path(sys.argv[1]),Path(__file__).resolve().parents[2]/'checks/results/mobile-1.3.3/play-menu/before-play.png')
