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
    return q-q.mean(),at


def match(raw,ref):
    y=np.frombuffer(raw,'<i2').astype(float);n=len(ref);size=1<<(len(y)+n-2).bit_length()
    cross=np.fft.irfft(np.fft.rfft(y,size)*np.conj(np.fft.rfft(ref,size)),size)[:len(y)-n+1]
    def sums(v):c=np.r_[0.,v.cumsum()];return c[n:]-c[:-n]
    scores=cross/(np.linalg.norm(ref)*np.sqrt(np.maximum(sums(y*y)-sums(y)**2/n,1.)))
    at=int(scores.argmax());return dict(peak=round(float(scores[at]),4),beforeTap=round(float(scores[:round(TAP_LEAD_IN*RATE)-n].max()),4),atMs=round(1000*at/RATE))


def original_window(raw,peak_ms,source_offset):
    """Use the independently matched stock passage and its exact offset in the
    source to locate playback. Don't call title music *before* the first sample
    of Original a mixed preview. Check all of the first two seconds, not a
    hand-picked quiet subwindow. Keep the pre-tap control and handoff time.
    """
    start=round(peak_ms*RATE/1000)-source_offset
    n=2*RATE
    if start<round(TAP_LEAD_IN*RATE) or 2*(start+n)>len(raw):
        raise ValueError(('No complete post-request Original window',start,len(raw)//2))
    return round(1000*start/RATE),raw[2*start:2*(start+n)]


def audition_pcm(tap):
    from tone_monitor import CUE_RATE,pulse_click_pcm
    from imageio_ffmpeg import get_ffmpeg_exe
    # Exactly TAP_LEAD_IN worth of samples from the dedicated output sink have
    # already been read when tap runs. No microphone, wall-clock/WebM offset,
    # best channel, repeated tap or recording of the user's music.
    stereo=np.frombuffer(pulse_click_pcm(tap),'<i2').reshape(-1,2).astype(np.int32)
    mono=(stereo.sum(1)//2).astype('<i2').tobytes()
    return subprocess.run([get_ffmpeg_exe(),'-nostdin','-loglevel','error','-f','s16le','-ar',str(CUE_RATE),'-ac','1','-i','pipe:0','-ar',str(RATE),'-f','s16le','pipe:1'],input=mono,capture_output=True,check=True,timeout=10).stdout
