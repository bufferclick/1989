"""Retain a short, uninterrupted ordinary-game excerpt for human motion review.
The small colour samples choose a time, not a pass or a frame-rate measurement.
Only the disposable, foreground rehearsal is recorded. No audio or forced actor.
"""
from contextlib import contextmanager
import re,subprocess
from PIL import Image


@contextmanager
def film(r,p,label):
    assert label in ('dio','hierophant') and r.M.endswith('.rehearsal') and p==r.COPY
    assert r.shell('getprop','ro.kernel.qemu')=='1' and r.base.foreground()==p
    def recorder_pid():return subprocess.run(['adb','shell','pidof','screenrecord'],capture_output=True,text=True,timeout=6).stdout.strip()
    assert not recorder_pid(),'Do not interfere with another capture'
    remote='/sdcard/1989-ordinary-'+label+'.mp4';local=r.D/('ordinary-'+label+'.mp4')
    process=subprocess.Popen(['adb','shell','screenrecord','--size','720x360','--bit-rate','2200000','--time-limit','150',remote])
    try:
        yield local
    finally:
        if process.poll() is None:
            pid=recorder_pid()
            if re.fullmatch(r'\d+',pid) and remote in r.shell('cat','/proc/'+pid+'/cmdline').replace('\0',' ').split():r.shell('kill','-2',pid)
        try:
            process.wait(timeout=18);r.adb('pull',remote,local,timeout=60)
        finally:
            r.shell('rm','-f',remote)
            if process.poll() is None:process.terminate();process.wait(timeout=6)


def excerpt(video,destination,score):
    from imageio_ffmpeg import get_ffmpeg_exe
    ff=get_ffmpeg_exe();assert 0<video.stat().st_size<=48<<20
    # Stream the downscaled frames: never keep the entire decoded recording in
    # memory. A repeated frame in this search is NOT evidence of animation.
    cmd=[ff,'-nostdin','-loglevel','error','-i',str(video),'-map','0:v:0','-an','-t','150','-vf','fps=4,scale=320:160','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    best=0;peak=0.;frames=0;size=320*160*3
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        try:
            for i in range(601):
                data=proc.stdout.read(size)
                if not data:break
                assert len(data)==size and i<600,'Unexpected ordinary recording length'
                with Image.frombytes('RGB',(320,160),data) as image:n=score(image)
                if n>best:best=n;peak=i/4
                frames+=1
        finally:proc.stdout.close()
        assert proc.wait(timeout=15)==0 and frames>=8,'Incomplete ordinary recording'
    # Keep the lead-up AND the peak (which may be a stock attack animation).
    # Encode from the original timeline without stitching, added frames or tint.
    duration=min(8.,frames/4);start=max(0.,min(peak-6.,frames/4-duration))
    subprocess.run([ff,'-nostdin','-y','-loglevel','error','-ss',str(start),'-i',str(video),'-map','0:v:0','-t',str(duration),'-an','-fps_mode','passthrough','-c:v','libx264','-preset','veryfast','-crf','22','-movflags','+faststart',str(destination)],check=True,timeout=40)
    assert 0<destination.stat().st_size<=8<<20
    return dict(file=destination.name,fromSeconds=start,windowSeconds=duration,peakSeconds=peak,colourPixels=best,assessment='human review required')
