"""Identify our original two-note signatures in the emulator's *output*.
Test runner only. No app permission, microphone, stored recording or stock game sample.
"""
import array
import math
import subprocess
import sys

RATE=8000
WINDOW=RATE//10
SINK='roto_music_fixture'
TONES={'title':680,'background':330,'chase':990}


def sample(hz,channel,t):
    # A quiet pilot note distinguishes our WAV from a similar pitch in the real score.
    a=2*math.pi*(hz+64*channel)*t
    return round(4100*math.sin(a)+2500*math.sin(a+2*math.pi*203*t))


def classify(pcm):
    data=array.array('h',pcm[:len(pcm)//2*2]);
    if sys.byteorder!='little':data.byteswap()
    basis={f:([math.cos(i*f*2*math.pi/RATE) for i in range(WINDOW)],
              [math.sin(i*f*2*math.pi/RATE) for i in range(WINDOW)])
           for hz in TONES.values() for f in (hz,hz+203)}
    def power(x,f):
        c,s=basis[f]
        return (sum(a*b for a,b in zip(x,c))**2+sum(a*b for a,b in zip(x,s))**2)*2/WINDOW
    current=dict.fromkeys(TONES,0);longest=current.copy();audible=0
    for start in range(0,len(data)-WINDOW+1,WINDOW):
        x=data[start:start+WINDOW];energy=sum(n*n for n in x);signal=energy>WINDOW*12**2;audible+=int(signal)
        for key,hz in TONES.items():
            # Stereo fixtures also have an independent right-hand pair. The monitor
            # mixes down to mono; never require identical bytes after the OS mixer.
            found=signal and power(x,hz)>.10*energy and power(x,hz+203)>.035*energy
            current[key]=current[key]+1 if found else 0;longest[key]=max(current[key],longest[key])
    return dict(windows=len(data)//WINDOW,audible=audible,longest=longest)


def capture():
    # Hard-coded monitor of a null sink created on this disposable runner. Never
    # fall back to a default source (which could be a microphone).
    rec=subprocess.run(['timeout','--kill-after=1','5','parec','--device='+SINK+'.monitor','--raw',
                        '--format=s16le','--channels=1','--rate='+str(RATE),'--latency-msec=80'],
                       capture_output=True,timeout=9)
    if rec.returncode not in (0,124):raise RuntimeError('Could not read the test output monitor: '+rec.stderr.decode(errors='replace')[:200])
    stats=classify(rec.stdout);assert stats['windows']>=15,('Too few emulator output samples',stats)
    return stats
