"""Identify our original two-note signatures in the emulator's *output*.
Test runner only. No app permission, microphone, stored recording or stock game sample.
"""
import array
import math
import os
from pathlib import Path
import tempfile
import time
import subprocess
import sys

RATE=8000
CUE_RATE=44100  # full rate of the stock ButtonClick, independent of the low-frequency WAV test
TONES={'title':680,'background':330,'chase':990}
TAP_LEAD_IN=1.2  # seconds after output capture starts, before dispatching a click
CHANNEL_STEP=64
PILOT=203


def sample(hz,channel,t):
    # A quiet pilot note distinguishes our WAV from a similar pitch in the real score.
    a=2*math.pi*(hz+CHANNEL_STEP*channel)*t
    return round(4100*math.sin(a)+2500*math.sin(a+2*math.pi*PILOT*t))


def classify(pcm, pitches, rate=RATE, *, compare_title=False):
    assert rate in (RATE,CUE_RATE)
    window=rate//10
    data=array.array('h',pcm[:len(pcm)//2*2]);
    if sys.byteorder!='little':data.byteswap()
    # Preserve the scene's pitch for the carrier AND the pilot. Never tune
    # either frequency to the observed output.
    assert pitches.keys()==TONES.keys()
    pairs={k:(hz*pitches[k],(hz+PILOT)*pitches[k]) for k,hz in TONES.items()}
    basis={f:([math.cos(i*f*2*math.pi/rate) for i in range(window)],
              [math.sin(i*f*2*math.pi/rate) for i in range(window)])
           for pair in pairs.values() for f in pair}
    def power(x,f):
        c,s=basis[f]
        return (sum(a*b for a,b in zip(x,c))**2+sum(a*b for a,b in zip(x,s))**2)*2/window
    current=dict.fromkeys(TONES,0);longest=current.copy();audible=0;both=0
    for start in range(0,len(data)-window+1,window):
        x=data[start:start+window];energy=sum(n*n for n in x);signal=energy>window*12**2;audible+=int(signal)
        for key,(hz,pilot) in pairs.items():
            # Stereo fixtures also have an independent right-hand pair. The monitor
            # mixes down to mono; never require identical bytes after the OS mixer.
            found=signal and power(x,hz)>.10*energy and power(x,pilot)>.035*energy
            current[key]=current[key]+1 if found else 0;longest[key]=max(current[key],longest[key])
        if compare_title and current['title'] and current['background']:both+=1
    result=dict(windows=len(data)//window,audible=audible,longest=longest,peakPcm=max(map(abs,data),default=0))
    if compare_title:result['mixedWindows']=both
    return result


def capture(pitches):
    return measure_output(lambda pcm:classify(pcm,pitches))


def measure_output(measure, during=None, *, rate=RATE, channels=1, post_tap=3.5):
    """Tap the disposable emulator's mixed *output* before the host sound driver.
    No microphone or default recording source. The console produces WebM; keep it
    only in a private RAM-backed directory, decode only the audio, return counts.
    An optional callback can press a visible control or observe the current frame.
    """
    assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
    # Keep the duration fixed before observing output. A quiet first second
    # must not change the start, cut off an onset, or select a different route.
    assert 0 < post_tap <= 6.5
    def console(*args):
        cmd=subprocess.run(['adb','emu',*args],capture_output=True,text=True,timeout=18)
        if cmd.returncode or cmd.stdout.strip().splitlines()[-1:]!=['OK'] or 'KO:' in cmd.stdout:
            raise RuntimeError('Emulator output capture: '+(cmd.stdout+cmd.stderr)[-250:])
    console('avd','hostmicoff')
    with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
        clip=Path(tmp)/'output.webm'
        console('screenrecord','start','--size','160x80','--fps','3','--time-limit','9',str(clip))
        try:
            if during is None:time.sleep(5)
            else:
                time.sleep(TAP_LEAD_IN);during();time.sleep(post_tap)
        finally:console('screenrecord','stop')
        return measure(output_pcm(clip,rate,channels))


def read_output(clip,pitches):return classify(output_pcm(clip),pitches)


def output_pcm(clip,rate=RATE,channels=1):
    assert rate in (RATE,CUE_RATE) and channels in (1,2)
    from imageio_ffmpeg import get_ffmpeg_exe
    if not clip.is_file() or not 0<clip.stat().st_size<8*1024*1024:raise RuntimeError('No bounded emulator output received')
    decode=subprocess.run([get_ffmpeg_exe(),'-nostdin','-loglevel','error','-i',str(clip),'-map','0:a:0',
                           '-t','8','-ac',str(channels),'-ar',str(rate),'-f','s16le','pipe:1'],capture_output=True,timeout=12)
    if decode.returncode:raise RuntimeError('No emulator audio stream to decode: '+decode.stderr.decode(errors='replace')[-180:])
    if len(decode.stdout)<15*(rate//10)*2*channels:raise RuntimeError('Too few emulator output samples')
    return decode.stdout


def fixture_volume(r):
    """Read the actual media level. Some system images accept a media_session
    --set command without changing the route. Never change a device's volume.
    """
    import re
    assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and r.shell('getprop','ro.kernel.qemu')=='1'
    out=r.shell('cmd','media_session','volume','--stream','3','--get')
    level=re.search(r'volume is (\d+) in range \[0\.\.(\d+)\]',out)
    if not level or not 0<int(level[1])<=int(level[2]):raise RuntimeError('No non-muted emulator media route: '+out[-200:])
    return tuple(map(int,level.groups()))


def pulse_click_pcm(during=None):
    """Lossless copy of the disposable emulator's dedicated output. The only
    allowed source is this job's named null-sink monitor, never an input device.
    Read the lead-in before dispatching, and bound both samples and wall clock.
    """
    import select,time
    assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
    sink='roto_music_fixture';assert os.environ.get('PULSE_SINK')==sink
    assert subprocess.check_output(['pactl','get-default-sink'],text=True).strip()==sink
    source=sink+'.monitor'
    proc=subprocess.Popen(['parec','--device='+source,'--format=s16le','--channels=2','--rate='+str(CUE_RATE),'--raw','--latency-msec=40'],stdout=subprocess.PIPE)
    pcm=bytearray();limit=time.monotonic()+12
    def read_to(n):
        fd=proc.stdout.fileno()
        while len(pcm)<n:
            if not select.select([fd],[],[],max(0,limit-time.monotonic()))[0]:raise RuntimeError('Emulator sink stopped delivering samples')
            data=os.read(fd,min(n-len(pcm),16384));
            if not data:raise RuntimeError('Emulator sink closed')
            pcm.extend(data)
    try:
        read_to(round(CUE_RATE*TAP_LEAD_IN)*4)
        if during:during()
        read_to(CUE_RATE*5*4)
    finally:
        proc.terminate();proc.wait(timeout=4);proc.stdout.close()
    return bytes(pcm)
