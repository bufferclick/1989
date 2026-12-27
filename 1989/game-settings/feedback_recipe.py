"""Check the *existing* stock Unity click route and decode its sample with FMOD.
The game plays the original AudioSource. The player neither needs a reconstructed
Vorbis codebook nor distributes a second copy of this sound. No PCM leaves the job.
"""
import array, hashlib, io, struct, sys, wave


def inspect_cue(raw, source, clip_id, clip, title):
    from fmod_toolkit import raw_to_wav

    owner, fields, _ = title['fields']['MainMenu']
    sound = fields['Sounds']
    assert owner == 'GameManager' and sound['m_FileID'] == 0
    row, = [r for r in title['sounds'] if r[1] == sound['m_PathID']]
    assert row[0] == 'UI/SoundClick' and row[2] == {'m_FileID':2, 'm_PathID':clip_id}
    assert clip['m_Name'] == 'ButtonClick' and (clip['m_Channels'],clip['m_Frequency']) == (1,44100)
    assert source == clip['m_Resource']['m_Source'] and len(raw) == clip['m_Resource']['m_Size']
    assert raw[:4] == b'FSB5' and struct.unpack_from('<II',raw,4) == (1,1) and struct.unpack_from('<I',raw,24) == (15,)
    wav, = raw_to_wav(raw,'click',1,44100).values()
    with wave.open(io.BytesIO(wav)) as w:
        assert (w.getnchannels(),w.getframerate(),w.getsampwidth()) == (1,44100,2)
        frames=w.getnframes();assert abs(frames/44100-clip['m_Length']) < .03
        data=array.array('h',w.readframes(frames))
    if sys.byteorder!='little':data.byteswap()
    peak=max(map(abs,data));assert len(data)==frames and peak>512 and len(set(data))>100
    return dict(owner=owner,source=row[0],clip=clip['m_Name'],frames=frames,rate=44100,peak=peak,
                bankSha256=hashlib.sha256(raw).hexdigest(),scope='Unity route and decoded stock cue; not audio output recorded from hardware')
