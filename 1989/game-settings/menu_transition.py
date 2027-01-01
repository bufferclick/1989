"""Measure a real menu tap in the signed game, not the steady open panel.
Compare actual screenrecord frames for whole-screen flashes/dropouts and compare
Unity buffer timestamps and Android lifecycle events across the same input.
"""
import json,re,subprocess,time
import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe


class FrameGap(AssertionError):
    def __init__(self,row):
        self.row=row;super().__init__('Unity presentation gap exceeded 650 ms',row)


def samples(frames,stamps,lo,hi):
    assert len(frames)>=6 and frames.ndim==3,'No display transition recording'
    low=np.percentile(frames,2,axis=(1,2));high=np.percentile(frames,99,axis=(1,2))
    assert min(high)>27 and max(low)<190 and min(high-low)>24,'Black, blank or bright flash in transition'
    before=[n for n in stamps if n<lo];after=[n for n in stamps if n>hi]
    assert before and after,'No Unity frames bracketing the actual tap'
    trace=[before[-1],*[n for n in stamps if lo<=n<=hi],after[0]];gap=round(max(np.diff(trace))/1e6,1)
    row=dict(displayFrames=len(frames),baselineMedianMs=round(float(np.median(np.diff(before)))/1e6,1) if len(before)>=2 else None,baselineMaxMs=round(float(max(np.diff(before)))/1e6,1) if len(before)>=2 else None,maxTapGapMs=gap,minBrightPercentile=round(float(min(high)),1))
    if gap>=650:raise FrameGap(row)
    return row


def press(r,p,x,y,name):
    pid=r.shell('pidof',p);assert re.fullmatch(r'[0-9]+',pid) and r.base.foreground()==p
    remote='/sdcard/1989-menu-tap.mp4';local=r.D/(name+'-tap.mp4')
    r.adb('logcat','-c');r.adb('logcat','-b','events','-c');rec=subprocess.Popen(['adb','shell','screenrecord','--size','480x240','--bit-rate','2400000','--time-limit','15',remote]);time.sleep(2)
    try:
        times=r.adb('shell',f'cat /proc/uptime; input tap {int(x)} {int(y)}; cat /proc/uptime').splitlines();lo,hi=(int(float(v.split()[0])*1e9) for v in times);time.sleep(2)
    finally:
        record_pid=r.shell('pidof','screenrecord');assert re.fullmatch(r'\d+',record_pid);r.shell('kill','-2',record_pid);rec.wait(timeout=15)
    assert r.base.foreground()==p and r.shell('pidof',p)==pid
    events=r.adb('logcat','-b','events','-d','-v','brief');assert not any(p+'/' in s and re.search(r'\b(?:wm|am)_(?:pause_activity|on_paused_called|stop_activity|create_activity)\b',s) for s in events.splitlines()),'Activity transition while opening game controls'
    raw=r.adb('logcat','-d','-v','raw','--pid',pid,'RotoBench:D','*:S');stamps=[int(v) for s in raw.splitlines() if re.fullmatch(r'(?:\d{8,}\s*)+',s.strip()) for v in s.split()];assert all(b>a for a,b in zip(stamps,stamps[1:]))
    # Only report Java UI timing if that very tap produced the trace. A fast
    # pre-draw is not a Unity present and never overrides a dropped game frame.
    marks=re.findall(r'(?m)^Library prepared=(true|false) queue=(\d+) open=(\d+) toPreDraw=(\d+)\s*$',raw)
    build={}
    if name=='open-mod-menu' and len(marks)==1:
        prepared,queue,opened,predraw=marks[0];build['libraryFromActionMs']=dict(prepared=prepared=='true',queue=int(queue),open=int(opened),toPreDraw=int(predraw))
    r.adb('pull',remote,local);r.shell('rm','-f',remote)
    raw=subprocess.check_output([get_ffmpeg_exe(),'-loglevel','error','-i',local,'-vf','scale=240:120','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','pipe:1'])
    try:row=samples(np.frombuffer(raw,np.uint8).reshape(-1,120,240),stamps,lo,hi+800_000_000)
    except FrameGap as miss:miss.row.update(build);raise
    row.update(build)
    print('::notice title=Menu tap transition::'+json.dumps(dict(action=name,**row)),flush=True);return row
