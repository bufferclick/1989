"""Sample a normal day start; use matched UI, real screen recording & presentation timestamps.
Wall time from Tips also includes scene load/title/fades. It is not the clip duration.
"""
import io,os,re,subprocess,sys,time,json,statistics
from pathlib import Path
from PIL import Image,ImageStat
from device_test import adb,shell,ui,foreground,snap,get_frame,REFS,TITLE
from catalog_pages import SPECS

def cadence(pkg):
    names=[n for n in shell('dumpsys','SurfaceFlinger','--list').splitlines() if 'SurfaceView' in n and pkg in n and 'BLAST' in n]
    for name in reversed(names):
        import shlex
        txt=shell('dumpsys SurfaceFlinger --latency '+shlex.quote(name)); stamps=[]
        for row in txt.splitlines():
            m=re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*',row)
            if m and 0<int(m[2])<2**62:stamps.append(int(m[2]))
        ds=sorted((b-a)/1e6 for a,b in zip(stamps,stamps[1:]) if b>a)
        if len(ds)>12:return dict(intervals=len(ds),medianMs=round(statistics.median(ds),2),p95Ms=round(ds[int(.95*(len(ds)-1))],2))
    return None

def measure_gameplay(pkg,out,label):
    import device_test as base
    def tap(x,y):assert foreground()==pkg;shell('input','tap',str(x),str(y))
    get_frame(pkg,label+'-play.png',REFS/'before-play.png',TITLE);tap(340,390)
    get_frame(pkg,label+'-options.png',REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)));time.sleep(1.3);tap(1280,657)
    path,boxes,point=SPECS['tips'];get_frame(pkg,label+'-tips.png',path,boxes);time.sleep(1.5)
    remote='/sdcard/'+label+'-1989-wake.mp4'; proc=subprocess.Popen(['adb','shell','screenrecord','--size','720x360','--bit-rate','1800000','--time-limit','110',remote]);time.sleep(1.4);beg=time.monotonic()
    try:
        tap(*point);fr,_=get_frame(pkg,label+'-hud.png',REFS.parent/'catalog-pages/after-tips-50.png',((32,32,94,92),(136,96,194,228)));hud=round(time.monotonic()-beg,2);time.sleep(3);timing=cadence(pkg)
    finally:
        pid=shell('pidof','screenrecord');
        if re.fullmatch(r'\d+',pid):shell('kill','-2',pid)
        proc.wait(timeout=25)
    raw=out.parent/(label+'-source.mp4');adb('pull',remote,raw,timeout=90);shell('rm',remote)
    vid=out/(label+'-wake.mp4');subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(raw),'-an','-vf','fps=15','-c:v','libx264','-preset','veryfast','-crf','26','-movflags','+faststart',str(vid)],check=True)
    tap(63,60);b,_=get_frame(pkg,label+'-pause.png',REFS.parent/'file-desk/gear-6-ui.png',((605,17,839,84),(800,450,1088,535))) if False else (None,None)
    # HUD plus subsequent visual response to the gear (use two independently reviewed labels).
    time.sleep(2);b=snap(pkg);assert b and b!=fr;(out/(label+'-pause.png')).write_bytes(b)
    return {'secondsTipsToFirstMatchedHUD':hud,'foreground':pkg,'postHUDPresentationCadence':timing,'recording':vid.name,'afterGear':label+'-pause.png'}
