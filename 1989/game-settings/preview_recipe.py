"""Make an Ogg *framing recipe*. No music sample/packet is a player asset.
On the phone the original packets come from the verified base game's resource.
Ogg headers use the pinned MIT python-fsb5 codec setup table, not the game audio.
"""
import base64,hashlib,json,struct,sys,zipfile
from pathlib import Path

# The non-holiday title, ordinary room, regular Granny chase (not spider).
CLIPS={'title':(0,3038144,627904),'background':(1,9072032,467168),'chase':(1,28066752,1085184)}

def spec(raw):
    import fsb5
    bank=fsb5.FSB5(raw);s,=bank.samples;assert bank.header.mode==fsb5.SoundFormat.VORBIS
    ogg=bytes(bank.rebuild_sample(s));start=bank.header.size+bank.header.sampleHeadersSize+bank.header.nameTableSize;assert raw[start:start+len(s.data)]==s.data
    pos=0;src=start;pages=[];out=bytearray();audio=False
    while pos<len(ogg):
        assert ogg[pos:pos+4]==b'OggS';head=ogg[pos:pos+27+ogg[pos+26]];laces=head[27:];data=ogg[pos+len(head):pos+len(head)+sum(laces)];pos+=len(head)+len(data)
        if not audio and len(pages)<2:
            assert (b'\x01vorbis' if not pages else b'\x05vorbis') in data
            blob=head+data;pages.append(base64.b64encode(blob).decode());out+=blob;continue
        audio=True;assert not head[5]&1 and laces[-1]<255;count=0;cursor=0;out+=head
        for v in laces:
            count+=v
            if v==255:continue
            # Only lengths and Ogg framing may go into the recipe. Verify each
            # whole packet can be copied from the user's original sample in order.
            assert struct.unpack_from('<H',raw,src)==(count,) and raw[src+2:src+2+count]==data[cursor:cursor+count];out+=raw[src+2:src+2+count];cursor+=count;src+=count+2;count=0
        pages.append(base64.b64encode(head).decode())
    assert audio and out==ogg and src<=len(raw)
    return dict(start=start,pages=pages,sha256=hashlib.sha256(raw).hexdigest(),ogg=hashlib.sha256(ogg).hexdigest(),ms=round(1000*s.samples/s.frequency))

def write(apk,path):
    from zipfile import ZipFile
    result={}
    with ZipFile(apk) as z:
        for k,(bank,off,n) in CLIPS.items():
            member='assets/bin/Data/sharedassets%d.resource'%bank
            with z.open(member) as f:f.seek(off);raw=f.read(n)
            result[k]=dict(member=member,offset=off,bytes=n,**spec(raw));print('::notice title=Original preview framing::'+k+' '+str(result[k]['ms'])+' ms; '+str(len(result[k]['pages']))+' pages',flush=True)
    path.write_text(json.dumps(result,separators=(',',':')))
if __name__=='__main__':
    try:write(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception:
        import traceback
        print('::error title=Original preview recipe::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-1600:]);raise
