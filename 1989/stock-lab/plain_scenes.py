"""Read only selected standard Unity scene/descriptor banks in a plain UnityFS container.
No extraction to paths, no code/track/media export. Unknown formats or flags are not processed.
"""
import io
import lzma
import re
import struct
from pathlib import PurePosixPath
from public_assets import stock_zip

MIB=1024**2
BANK=re.compile(r'level[0-7]|globalgamemanagers\.assets|sharedassets[0-3]\.assets')

class Unsupported(ValueError): pass

def need(ok,reason):
    if not ok:raise Unsupported(reason)

def exact(f,n):
    out=f.read(n);need(len(out)==n,'Truncated data');return out

def fields(f,fmt):return struct.unpack(fmt,exact(f,struct.calcsize(fmt)))

def cstr(f,limit):
    b=bytearray()
    for _ in range(limit):
        ch=exact(f,1)
        if ch==b'\0':return b.decode('utf-8')
        b+=ch
    raise Unsupported('Overlong name')

def expand(buf,codec,size):
    need(0<size<=32*MIB,'Block outside read budget')
    if codec==0:b=buf
    elif codec in (2,3):
        import lz4.block
        b=lz4.block.decompress(buf,uncompressed_size=size)
    elif codec==1:
        prop,window=struct.unpack('<BI',buf[:5]);need(prop<225 and 4096<=window<=32*MIB,'Unsupported LZMA header')
        filt={'id':lzma.FILTER_LZMA1,'dict_size':window,'lc':prop%9,'lp':prop//9%5,'pb':prop//45}
        b=lzma.LZMADecompressor(format=lzma.FORMAT_RAW,filters=[filt]).decompress(buf[5:],max_length=size+1)
    else:raise Unsupported('Unsupported compression')
    need(len(b)==size,'Block length mismatch');return b

def select(buf, bank_pattern=BANK):
    f=io.BytesIO(buf);need(cstr(f,16)=='UnityFS','Not a standard UnityFS container')
    version,=fields(f,'>I');need(version in (6,7,8),'Unsupported UnityFS version');cstr(f,64);rev=cstr(f,64)
    m=re.fullmatch(r'(\d+)\.(\d+)\.(\d+)f\d+',rev);need(m,'Only standard release revisions supported');engine=tuple(map(int,m.groups()))
    size,packed,raw,flags=fields(f,'>QIII');need(size==len(buf) and 0<packed<=4*MIB and 0<raw<=4*MIB,'Unsupported directory')
    # Only known plain archive layouts; alignment bit allowed only on versions where documented.
    modern=(engine[0]>2022 or engine[0]==2022 and engine>=(2022,1,1) or engine[0]==2021 and engine>=(2021,3,2) or engine[0]==2020 and engine>=(2020,3,34))
    permitted=0xc0|3|(0x200 if modern else 0)
    need(flags&0x40 and not flags&~permitted,'Unsupported container flags; not inspecting contents')
    if version>=7 or engine[0]==2019 and engine>=(2019,4,15):f.seek((-f.tell())%16,1)
    first=f.tell();at_end=bool(flags&0x80)
    if at_end:f.seek(size-packed)
    toc=io.BytesIO(expand(exact(f,packed),flags&3,raw));start=first if at_end else f.tell()
    if flags&0x200:start+=(-start)%16
    exact(toc,16);n,=fields(toc,'>I');need(0<n<32768,'Unexpected block count');blocks=[];total=0;filepos=start
    for _ in range(n):
        length,storage,bits=fields(toc,'>IIH')
        need(not bits&~0x43 and 0<length<=32*MIB and 0<storage<=33*MIB,'Unsupported block layout')
        blocks.append((total,length,filepos,storage,bits&3));total+=length;filepos+=storage
    need(filepos<=size-(packed if at_end else 0) and total<=4*1024*MIB,'Invalid bundle extents')
    n,=fields(toc,'>I');need(0<n<=4096,'Unexpected directory count');selected={};budget=0;omitted=[]
    for _ in range(n):
        off,length,_=fields(toc,'>QQI');name=cstr(toc,512);base=PurePosixPath(name).name
        if not bank_pattern.fullmatch(base):continue
        need(off+length<=total and base not in selected,'Invalid scene descriptor')
        if length>96*MIB or budget+length>256*MIB:omitted.append(base);continue
        selected[base]=(off,off+length,bytearray());budget+=length
    need(toc.tell()==raw,'Unexpected trailing directory data')
    for pos,length,src,storage,codec in blocks:
        hits=[v for v in selected.values() if v[0]<pos+length and v[1]>pos]
        if not hits:continue
        data=expand(buf[src:src+storage],codec,length)
        for a,b,dst in hits:dst.extend(data[max(0,a-pos):min(length,b-pos)])
    need(all(len(b)==end-start for start,end,b in selected.values()),'Missing scene bytes')
    return {k:bytes(v[2]) for k,v in selected.items()},{'revision':rev,'selectedBanks':sorted(selected),'overBudgetBanks':sorted(omitted)}

def banks(apk, bank_pattern=BANK):
    with stock_zip(apk) as z:
        path='assets/bin/Data/data.unity3d';entries=z.namelist()
        if path in entries:
            e=z.getinfo(path);need(entries.count(path)==1 and e.file_size<=320*MIB and not e.flag_bits&1,'Unsupported APK data container');return select(z.read(e), bank_pattern)
        out={};total=0
        for e in z.infolist():
            if not e.filename.startswith('assets/bin/Data/'):continue
            name=e.filename.removeprefix('assets/bin/Data/')
            if not bank_pattern.fullmatch(name):continue
            need(not e.flag_bits&1 and name not in out and e.file_size<=96*MIB,'Unsupported loose bank');total+=e.file_size;need(total<=256*MIB,'Loose bank budget exceeded');out[name]=z.read(e)
        need(out,'No supported scene banks found');return out,{'selectedBanks':sorted(out),'overBudgetBanks':[]}
