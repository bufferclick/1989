"""Make original test tones and check installed clip and stream contents, not audible playback."""
import struct, re, wave, zipfile
from recipe import ASSET, select, read
from music_clips import CLIPS
from tone_monitor import sample


def tone(path,rate,ch,hz,gains=None):
    gains=(1.,)*ch if gains is None else gains
    assert len(gains)==ch and all(0<g<=2 for g in gains)
    pcm=b''.join(struct.pack('<'+'h'*ch,*[round(gains[i]*sample(hz,i,n/rate)) for i in range(ch)]) for n in range(rate*2))
    with wave.open(str(path),'wb') as w:w.setparams((ch,2,rate,0,'NONE','not compressed'));w.writeframes(pcm)
    return pcm


def clips(filename):
    with zipfile.ZipFile(filename) as z:banks,_=select(z.read(ASSET),re.compile(r'sharedassets[01]\.assets'))
    return {i:{o.path_id:o.read_typetree() for o in read(banks[f'sharedassets{i}.assets']).objects.values() if o.type.name=='AudioClip'} for i in CLIPS}


def source_pitches(apk):
    """Predict the two notes at the output from the *stock* AudioSource, not a
    best fit to the recording. BG_Musik plays both frequencies 1.3× faster.
    These are regular title/bedroom/hunt sources, not the spider or a cutscene.
    """
    sources=[('level0','title',2098,'Music_Normal',707,1.),
             ('level1','background',23689,'BG_Musik',1731,1.3),
             ('level1','chase',23662,'GrannyHuntMusic',1993,1.)]
    with zipfile.ZipFile(apk) as z:scenes,_=select(z.read(ASSET),re.compile(r'level[01]'))
    pitches={}
    for name,data in scenes.items():
        sf=read(data)
        for scene,key,ident,go,clip,expected in sources:
            if scene!=name:continue
            obj=sf.objects[ident];assert obj.type.name=='AudioSource';t=obj.read_typetree()
            assert sf.objects[t['m_GameObject']['m_PathID']].peek_name()==go
            assert t.get('m_audioClip',t.get('m_Resource'))=={'m_FileID':2,'m_PathID':clip}
            assert t['Loop'] and not t['Mute'] and abs(t['m_Pitch']-expected)<1e-5
            pitches[key]=t['m_Pitch']
    assert set(pitches)=={key for _,key,*_ in sources}
    return pitches


def verify(original,filename,baseline,chosen,spider,lossy=()):
    from fmod_toolkit import raw_to_wav
    import io
    got=clips(filename);assert got.keys()==baseline.keys()
    with zipfile.ZipFile(filename) as signed,zipfile.ZipFile(original) as stock:
        for i,groups in CLIPS.items():
            member=f'assets/bin/Data/sharedassets{i}.resource';before=stock.read(member);data=signed.read(member);assert data.startswith(before)
            assert got[i].keys()==baseline[i].keys();wanted={n:('chase' if spider and k=='spider' else k) for k,ns in groups.items() for n in ns};locations={};end=len(before)
            assert set(wanted).issubset({v['m_Name'] for v in got[i].values()})
            for ident,c in got[i].items():
                n=c['m_Name'];k=wanted.get(n);old=baseline[i][ident]
                if k not in chosen:assert c==old,n;continue
                changed={'m_Frequency','m_Channels','m_BitsPerSample','m_LoadType','m_CompressionFormat','m_Length','m_Resource'}
                assert c.keys()==old.keys() and all(c[key]==old[key] for key in c.keys()-changed),n
                hz,ch,pcm=chosen[k];rs=c['m_Resource'];assert rs['m_Source']==member.split('/')[-1] and c['m_Frequency']==hz and c['m_Channels']==ch and c['m_BitsPerSample']==16 and c['m_LoadType']==2 and c['m_CompressionFormat']==0 and abs(c['m_Length']-2)<(.2 if k in lossy else 1e-6),n
                off,size=rs['m_Offset'],rs['m_Size'];assert len(before)<=off and off%32==0 and off+size<=len(data);end=max(end,off+size)
                if k in locations:assert locations[k]==(off,size);continue
                locations[k]=(off,size);wav,=raw_to_wav(data[off:off+size],'test',ch,hz).values()
                with wave.open(io.BytesIO(wav)) as w:
                    assert w.getframerate()==hz and w.getnchannels()==ch
                    actual=w.readframes(w.getnframes());assert abs(len(actual)/(2*ch*hz)-c['m_Length'])<1./hz
                    if k not in lossy:assert actual==pcm
                    else:
                        # Lossy compression introduces priming, not a new song.
                        # Independently compare both encoded channels with the source tone.
                        import numpy as np
                        for channel in range(ch):
                            a=np.frombuffer(actual,dtype='<i2')[channel::ch].astype(float);b=np.frombuffer(pcm,dtype='<i2')[channel::ch].astype(float)
                            ref=b[hz//2:hz//2+hz//12:4];sig=a[hz//3:hz:4];corr=np.correlate(sig,ref,'valid');at=int(corr.argmax());assert corr[at]/(np.linalg.norm(ref)*np.linalg.norm(sig[at:at+len(ref)]))>.94,n
            assert end==len(data),'Unexpected second copy or unbound audio'
