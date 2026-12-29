"""Identify the actual beginning of the selected stock title in emulator *output*.
No reference, screen/audio recording or game packet is published. Peak and lag only.
"""
import subprocess,zipfile
import numpy as np
from tone_monitor import RATE,TAP_LEAD_IN


def reference(apk):
    import fsb5
    from imageio_ffmpeg import get_ffmpeg_exe
    from preview_recipe import CLIPS
    bank,off,n=CLIPS['title']
    with zipfile.ZipFile(apk) as z,z.open(f'assets/bin/Data/sharedassets{bank}.resource') as f:
        f.seek(off);fsb=fsb5.FSB5(f.read(n))
    original=bytes(fsb.rebuild_sample(fsb.samples[0]));pcm=subprocess.run([get_ffmpeg_exe(),'-nostdin','-loglevel','error','-i','pipe:0','-t','2','-ar',str(RATE),'-ac','1','-f','s16le','pipe:1'],input=original,capture_output=True,check=True,timeout=10).stdout
    v=np.frombuffer(pcm,'<i2').astype(float);width=RATE//2
    # Select one clearly audible passage based on the source alone, before the tap.
    at=max(range(0,len(v)-width,RATE//8),key=lambda i:np.var(v[i:i+width]));q=v[at:at+width];assert q.std()>12
    return q-q.mean()


def match(raw,ref):
    y=np.frombuffer(raw,'<i2').astype(float);n=len(ref);size=1<<(len(y)+n-2).bit_length()
    cross=np.fft.irfft(np.fft.rfft(y,size)*np.conj(np.fft.rfft(ref,size)),size)[:len(y)-n+1]
    def sums(v):c=np.r_[0.,v.cumsum()];return c[n:]-c[:-n]
    scores=cross/(np.linalg.norm(ref)*np.sqrt(np.maximum(sums(y*y)-sums(y)**2/n,1.)))
    at=int(scores.argmax());return dict(peak=round(float(scores[at]),4),beforeTap=round(float(scores[:round(TAP_LEAD_IN*RATE)-n].max()),4),atMs=round(1000*at/RATE))
