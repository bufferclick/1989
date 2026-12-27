"""A read recipe for the verified original button font. Output contains only glyph
metrics, extents and hashes. Pixels never travel in a player APK or release pack.
"""
import hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'intro-lab'),str(ROOT/'spawn-lab')]
from survey import Level
from recipe import ASSET,read,select,stock_zip,directory,expand


def describe(apk):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);l=Level(z,raw);s=read(select(raw,re.compile(r'sharedassets0\.assets'))[0]['sharedassets0.assets'])
    font=l.typed(s.objects[844]);face=font['m_FaceInfo'];assert face['m_FamilyName']=='Monotype Corsiva' and face['m_PointSize']==70
    atlas=s.objects[font['m_AtlasTextures'][0]['m_PathID']].read_typetree();stream=atlas['m_StreamData'];assert (atlas['m_TextureFormat'],atlas['m_Width'],atlas['m_Height'],stream['size'])==(1,512,512,262144)
    glyph={g['m_Index']:g for g in font['m_GlyphTable']};chars=[]
    for ch in font['m_CharacterTable']:
        c=ch['m_Unicode'];g=glyph[ch['m_GlyphIndex']];m=g['m_Metrics'];r=g['m_GlyphRect'];assert g['m_AtlasIndex']==0
        if 33<=c<=0xffff:chars.append([c,*[r[k] for k in ('m_X','m_Y','m_Width','m_Height')],*[m[k] for k in ('m_HorizontalBearingX','m_HorizontalBearingY','m_HorizontalAdvance')]])
    assert set(range(65,91))<=set(r[0] for r in chars);_,_,rows,banks=directory(raw);start=banks[stream['path']][0]+stream['offset'];blocks=[];pixels=b''
    for pos,at,n,c,flags in rows:
        a=max(start,pos)-pos;b=min(pos+n,start+stream['size'])-pos
        if a<b:
            data=expand(raw[at:at+c],flags&63,n);pixels+=data[a:b];blocks.append([at,n,c,flags&63,a,b])
    assert len(pixels)==262144 and len(set(pixels))>=128
    return dict(glyphs=chars,blocks=blocks,sha256=hashlib.sha256(pixels).hexdigest())

if __name__=='__main__':Path(sys.argv[2]).write_text(json.dumps(describe(Path(sys.argv[1])),separators=(',',':')))
