"""Is the stock ButtonClick in the output of the signed game? Only scores leave RAM."""
import json
import re
import subprocess
import zipfile
import numpy as np
from tone_monitor import CHANNEL_STEP, PILOT, RATE, TONES, classify, measure_output


def reference(apk, title_clips):
    from recipe import ASSET, read, select
    from fmod_toolkit import raw_to_wav
    from imageio_ffmpeg import get_ffmpeg_exe
    clip=title_clips[699];bank=clip['m_Resource']
    assert clip['m_Name']=='ButtonClick' and (clip['m_Frequency'],clip['m_Channels'])==(44100,1)
    assert bank['m_Source']=='sharedassets0.resource' and 0<bank['m_Size']<8192
    with zipfile.ZipFile(apk) as z:
        scene=read(select(z.read(ASSET),re.compile('level0'))[0]['level0'])
        source=scene.objects[2102].read_typetree();assert source.get('m_audioClip',source.get('m_Resource'))=={'m_FileID':2,'m_PathID':699}
        assert scene.objects[source['m_GameObject']['m_PathID']].peek_name()=='SoundClick'
        with z.open('assets/bin/Data/'+bank['m_Source']) as f:
            f.seek(bank['m_Offset']);raw=f.read(bank['m_Size'])
    wav,=raw_to_wav(raw,'cue',1,44100).values()
    pitch=source['m_Pitch'];assert .5<=pitch<=2.
    pcm=subprocess.run([get_ffmpeg_exe(),'-loglevel','error','-f','wav','-i','pipe:0','-af',f'asetrate={round(44100*pitch)}',
                        '-ar',str(RATE),'-ac','1','-f','s16le','pipe:1'],input=wav,capture_output=True,check=True,timeout=8).stdout
    assert .1<len(pcm)/(2*RATE)<.45
    return pcm


def fixture_notches():
    # Reject *only* the four known notes of our own stereo title WAV. The filter
    # is fixed before listening. It is applied to both the microphone-free mix
    # and the independently decoded cue; no sound is changed in the game.
    i=np.arange(-384,385);band=2*16/RATE*np.sinc(2*16/RATE*i)*np.hanning(len(i));band/=band.sum()
    h=np.zeros_like(band);h[len(h)//2]=1
    for channel in (0,1):
        for delta in (0,PILOT):
            freq=TONES['title']+CHANNEL_STEP*channel+delta
            h-=2*band*np.cos(2*np.pi*freq/RATE*i)
    return h


def match(pcm, cue):
    # First differences suppress the underlying title score. Compare the entire
    # click, normalized for mixer volume, not a single loud peak after a press.
    x,t=(np.diff(np.frombuffer(p,dtype='<i2').astype(np.float64)) for p in (pcm,cue))
    assert RATE//12<t.size<RATE//2 and x.size>=RATE*3//2
    h=fixture_notches();original=np.dot(t,t);t=np.convolve(t,h);x=np.convolve(x,h);n=t.size
    t-=t.mean();energy=np.dot(t,t);assert energy>.5*original>0, 'Fixture notes overlap too much of the stock cue'
    def sums(v):
        cs=np.r_[0.,np.cumsum(v)];return cs[n:]-cs[:-n]
    norm=sums(x*x)-sums(x)**2/n
    scores=np.correlate(x,t,'valid')/np.sqrt(energy*np.maximum(norm,1.))
    samples=int(np.argmax(scores))
    return dict(peak=round(float(scores[samples]),4),atMs=round(1000*samples/RATE),
                beforeTap=round(float(scores[:RATE//2].max()),4))


def passed(scores):
    return (scores.keys()=={'noTap','Play','Mod Menu','Close'} and scores['noTap']['peak']<.35 and
            scores['noTap'].get('fixtureTitleWindows',0)>=5 and
            all(scores[k]['beforeTap']<.35 and scores[k]['peak']>=.65 and scores[k]['atMs']>=650 for k in ('Play','Mod Menu','Close')))


def observe(r,p,title_clips,title,pitches):
    cue=reference(r.APK,title_clips);scores={};intro=r.intro_tools()
    def take(name,press=None):
        assert r.base.foreground()==p
        def measure(pcm):
            score=match(pcm,cue)
            if name=='noTap':score['fixtureTitleWindows']=classify(pcm,pitches)['longest']['title']
            return score
        scores[name]=measure_output(measure,press)
        assert r.base.foreground()==p
        print('::notice title=Game click sample::'+name+' '+json.dumps(scores[name]),flush=True)
    title(p);take('noTap');take('Play',lambda:intro.tap(p,340,390))
    intro.frame(p,'click-opened-options',r.base.REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)))
    r.base.start(p,r.STATS_ACTIVITY);title(p);take('Mod Menu',lambda:intro.tap(p,340,490))
    def control(label):return r.ui.wait(lambda n:n.get('package')==p and label==n.get('text'))
    control('Mod Menu');close=control('Close')
    def dismiss():
        assert r.base.foreground()==p;r.ui.tap(close)
    take('Close',dismiss);title(p)
    return scores
