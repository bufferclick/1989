"""Is the stock ButtonClick in the output of the signed game? Only scores leave RAM."""
import json
import re
import subprocess
import zipfile
import numpy as np
from tone_monitor import CHANNEL_STEP, CUE_RATE, PILOT, TAP_LEAD_IN, TONES, classify, measure_output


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
                        '-ar',str(CUE_RATE),'-ac','1','-f','s16le','pipe:1'],input=wav,capture_output=True,check=True,timeout=8).stdout
    assert .1<len(pcm)/(2*CUE_RATE)<.45
    return pcm


def fixture_notches():
    # Remove only the four known notes of our own title fixture from BOTH
    # signals during analysis. This filter never runs in the game.
    radius = round(.048 * CUE_RATE)
    i = np.arange(-radius, radius + 1)
    bandwidth = 32 / CUE_RATE
    band = bandwidth * np.sinc(bandwidth * i) * np.hanning(len(i))
    band /= band.sum()
    h = np.zeros_like(band)
    h[radius] = 1
    for channel in (0, 1):
        for delta in (0, PILOT):
            freq = TONES['title'] + CHANNEL_STEP * channel + delta
            h -= 2 * band * np.cos(2 * np.pi * freq / CUE_RATE * i)
    return h


def fft_length(n):
    return 1 << (n - 1).bit_length()


def convolve(a, b):
    n = len(a) + len(b) - 1
    m = fft_length(n)
    return np.fft.irfft(np.fft.rfft(a, m) * np.fft.rfft(b, m), m)[:n]


def window_sums(v, n):
    cs = np.r_[0., np.cumsum(v)]
    return cs[n:] - cs[:-n]


def shifted_references(template):
    # A real click need not begin exactly on the recorder's sample boundary.
    # Interpolate only its delay, not its pitch or duration. Use zero padding
    # rather than wrapping the end of the click into the start.
    pad = 64
    size = fft_length(len(template) + 2 * pad)
    spectrum = np.fft.rfft(np.pad(template, pad), size)
    freq = np.fft.rfftfreq(size)
    for shift in (0., .25, .5, .75):
        shifted = np.fft.irfft(spectrum * np.exp(-2j * np.pi * shift * freq), size)
        ref = shifted[pad:pad + len(template)]
        yield shift, ref - ref.mean()


def match(pcm, cue):
    # 8 kHz suffices for low test notes, but loses most of a 44.1 kHz click's
    # bandwidth. Compare the entire stock cue at its own sample rate. First
    # differences suppress rumble; normalization is independent of volume.
    x, t = (np.diff(np.frombuffer(p, dtype='<i2').astype(np.float64)) for p in (pcm, cue))
    assert CUE_RATE // 12 < t.size < CUE_RATE // 2 and x.size >= CUE_RATE * 3 // 2
    h = fixture_notches()
    original = np.dot(t, t)
    t = convolve(t, h)
    x = convolve(x, h)
    assert np.dot(t, t) > .5 * original > 0, 'Fixture notes overlap too much of the stock cue'

    n = len(t)
    denom = np.sqrt(np.maximum(window_sums(x * x, n) - window_sums(x, n)**2 / n, 1.))
    size = fft_length(len(x) + n - 1)
    spectrum = np.fft.rfft(x, size)
    peak = pre = -1.
    when = 0
    for shift, ref in shifted_references(t):
        # Valid lags only. Normalize each shifted template and every output window.
        cross = np.fft.irfft(spectrum * np.conj(np.fft.rfft(ref, size)), size)[:len(denom)]
        scores = cross / (np.linalg.norm(ref) * denom)
        idx = int(np.argmax(scores))
        # Include only windows wholly inside the no-input lead-in.
        pre = max(pre, float(scores[:round(TAP_LEAD_IN * CUE_RATE) - n].max()))
        if scores[idx] > peak:
            peak, when = float(scores[idx]), idx + shift
            # Diagnostics only: locate where the full-cue match was lost, at
            # the SAME alignment (not a separate best fit for each segment).
            boundaries=np.searchsorted(np.cumsum(ref*ref), np.dot(ref,ref)*np.array([.25,.5,.75]))
            quarters=[]
            for a,b in zip([0,*boundaries],[*boundaries,len(ref)]):
                y=x[idx+a:idx+b];q=ref[a:b];quarters.append(round(float(np.dot(y,q)/max(1.,np.linalg.norm(y)*np.linalg.norm(q))),3))
    return dict(rate=CUE_RATE, peak=round(peak, 4), atMs=round(1000 * when / CUE_RATE), beforeTap=round(pre, 4),quarters=quarters)


def passed(scores):
    if scores.keys() != {'noTap', 'Play', 'Mod Menu', 'Close'}:
        return False
    negative = scores['noTap']
    return (negative['peak'] < .35 and negative.get('fixtureTitleWindows', 0) >= 5 and
            all(scores[k]['beforeTap'] < .35 and scores[k]['peak'] >= .65 and
                scores[k]['atMs'] >= TAP_LEAD_IN * 1000 for k in ('Play', 'Mod Menu', 'Close')))


def click_channels(pcm):
    """One stereo output take. Music and the original full-cue gate both use the
    downmix. Return a fixed second channel for diagnostics, not a best-of-two.
    """
    both=np.frombuffer(pcm,dtype='<i2').reshape(-1,2)
    mix=(both.astype(np.int32).sum(axis=1)//2).astype('<i2').tobytes()
    return mix,both[:,1].tobytes()


def observe(r,p,title_clips,title,pitches,level):
    from tone_monitor import fixture_volume, pulse_click_pcm
    cue=reference(r.APK,title_clips);scores={};intro=r.intro_tools()
    # Pick ONE backend from a no-tap calibration, before testing any button. No
    # taking the better score per tap. Avoid the lossy video/audio encoder where
    # the real virtual output is available and demonstrably playing the title.
    title(p);assert fixture_volume(r)==level
    pulse_ok=False
    try:pulse_ok=classify(click_channels(pulse_click_pcm())[0],pitches,CUE_RATE)['longest']['title']>=5
    except (OSError,RuntimeError,subprocess.SubprocessError):pass
    backend='dedicated PulseAudio output' if pulse_ok else 'emulator console output'
    print('::notice title=Click output route::'+backend,flush=True)
    def take(name,press=None):
        assert r.base.foreground()==p
        def measure(pcm):
            mix,right=click_channels(pcm);score=match(mix,cue)
            score['rightChannelPeak']=match(right,cue)['peak']
            if name=='noTap':score['fixtureTitleWindows']=classify(mix,pitches,CUE_RATE)['longest']['title']
            return score
        assert fixture_volume(r)==level,'AVD volume changed during a button take'
        scores[name]=measure(pulse_click_pcm(press)) if pulse_ok else measure_output(measure,press,rate=CUE_RATE,channels=2)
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
