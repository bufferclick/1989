"""Make original test tones and check installed clip and stream contents, not audible playback."""
import struct, re, wave, zipfile
from recipe import ASSET, select, read
from music_clips import CLIPS
from tone_monitor import sample


def tone(path,rate,ch,hz):
    pcm=b''.join(struct.pack('<'+'h'*ch,*[sample(hz,i,n/rate) for i in range(ch)]) for n in range(rate*2))
    with wave.open(str(path),'wb') as w:w.setparams((ch,2,rate,0,'NONE','not compressed'));w.writeframes(pcm)
    return pcm


def clips(filename):
    with zipfile.ZipFile(filename) as z:banks,_=select(z.read(ASSET),re.compile(r'sharedassets[01]\.assets'))
    return {i:{o.path_id:o.read_typetree() for o in read(banks[f'sharedassets{i}.assets']).objects.values() if o.type.name=='AudioClip'} for i in CLIPS}


def verify(original,filename,baseline,chosen,spider):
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
                hz,ch,pcm=chosen[k];rs=c['m_Resource'];assert rs['m_Source']==member.split('/')[-1] and c['m_Frequency']==hz and c['m_Channels']==ch and c['m_BitsPerSample']==16 and c['m_LoadType']==2 and c['m_CompressionFormat']==0 and abs(c['m_Length']-2)<1e-6,n
                off,size=rs['m_Offset'],rs['m_Size'];assert len(before)<=off and off%32==0 and off+size<=len(data);end=max(end,off+size)
                if k in locations:assert locations[k]==(off,size);continue
                locations[k]=(off,size);wav,=raw_to_wav(data[off:off+size],'test',ch,hz).values()
                with wave.open(io.BytesIO(wav)) as w:assert w.getframerate()==hz and w.getnchannels()==ch and w.readframes(w.getnframes())==pcm
            assert end==len(data),'Unexpected second copy or unbound audio'
