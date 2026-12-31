"""Describe the six original gameplay button faces. The shipped JSON contains
only source extents, digest, dimensions and glyph metrics, never game pixels.
"""
import hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'intro-lab')]
from survey import Level
from recipe import ASSET,read,select,stock_zip,directory,expand

SPRITES={'Main':(2124,'PushHand'),'Crouch':(2101,'StandButton'),'Ring':(2119,'JoystickRing2'),'Knob':(2127,'Joystick 1'),'Settings':(2120,'OptionButtonInGame')}

def source(raw,rows,banks,tex):
    w,h,fmt=(tex[k] for k in ('m_Width','m_Height','m_TextureFormat'));d=tex['m_StreamData'];n=d['size'];size=w*h*(4 if fmt==4 else 1)
    assert fmt in (1,4,47) and n==size and 0<w<=512 and 0<h<=512 and not tex['image data']
    base,span=banks[d['path']];off=d['offset'];assert 0<=off<=span-n;start=base+off;blocks=[];pixels=bytearray()
    for pos,at,plain,encoded,flags in rows:
        a=max(pos,start)-pos;b=min(pos+plain,start+n)-pos
        if a<b:
            pixels.extend(expand(raw[at:at+encoded],flags&63,plain)[a:b]);blocks.append([at,plain,encoded,flags&63,a,b])
    assert len(pixels)==n
    return dict(w=w,h=h,format=fmt,blocks=blocks,sha256=hashlib.sha256(pixels).hexdigest()),bytes(pixels)

def describe(apk,references=None,geometry=None):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);level=Level(z,raw);title=read(select(raw,re.compile(r'sharedassets0\.assets'))[0]['sharedassets0.assets'])
    sys.path.insert(0,str(ROOT/'control-studio'));from play_geometry import surfaces
    if geometry is not None:geometry.write_text(json.dumps(surfaces(level),separators=(",",":")))
    _,_,rows,banks=directory(raw);spec={};images={}
    for key,(idx,name) in SPRITES.items():
        sprite=level.shared.objects[idx].read_typetree();rd=sprite['m_RD'];assert sprite['m_Name']==name and rd['settingsRaw']==64
        tex=level.shared.objects[rd['texture']['m_PathID']].read_typetree();rect=sprite['m_Rect'];assert (rect['x'],rect['y'],rect['width'],rect['height'])==(0,0,tex['m_Width'],tex['m_Height'])
        spec[key],data=source(raw,rows,banks,tex)
        if references is not None:
            # Independent reader on the test runner, not the Android decoder.
            from PIL import Image
            import texture2ddecoder
            w,h=tex['m_Width'],tex['m_Height'];images[key]=(Image.frombytes('RGBA',(w,h),data) if tex['m_TextureFormat']==4 else Image.frombytes('RGBA',(w,h),texture2ddecoder.decode_etc2a8(data,w,h),'raw','BGRA')).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    font=level.typed(title.objects[845]);assert font['m_Name']=='Monotype-Corsiva-Bold SDF';atlas=title.objects[font['m_AtlasTextures'][0]['m_PathID']].read_typetree()
    letters={};glyphs={g['m_Index']:g for g in font['m_GlyphTable']}
    for ch in font['m_CharacterTable']:
        c=chr(ch['m_Unicode']);
        if c not in 'DROPUSE':continue
        g=glyphs[ch['m_GlyphIndex']];r=g['m_GlyphRect'];m=g['m_Metrics'];assert g['m_AtlasIndex']==0
        letters[c]=[r[k] for k in ('m_X','m_Y','m_Width','m_Height')]+[m[k] for k in ('m_HorizontalBearingX','m_HorizontalBearingY','m_HorizontalAdvance')]
    assert set(letters)==set('DROPUSE');spec['Labels'],data=source(raw,rows,banks,atlas);spec['Labels']['letters']=letters
    if references is not None:
        import math
        from PIL import ImageDraw
        references.mkdir(parents=True,exist_ok=True);ring=images.pop('Ring');stick=Image.merge('RGBA',tuple(c.point(lambda n:round(n*.53773582)) for c in ring.split()[:3])+(ring.getchannel('A'),));stick.alpha_composite(images.pop('Knob').resize(ring.size,Image.Resampling.BILINEAR));images['Joystick']=stick
        mask=Image.frombytes('L',(512,512),data).transpose(Image.Transpose.FLIP_TOP_BOTTOM).point(lambda n:max(0,min(255,(n-99)*10)))
        for key in ('Drop','Use'):
            word=Image.new('RGBA',(math.ceil(sum(letters[c][6] for c in key.upper())+8),80));at=4.
            for c in key.upper():
                x,y,w,h,left,top,advance=letters[c];tile=Image.new('RGBA',(w,h),'white');tile.putalpha(mask.crop((x,512-y-h,x+w,512-y)));word.alpha_composite(tile,(round(at+left),round(57-top)));at+=advance
            if key=='Drop':ImageDraw.Draw(word).rectangle((4,66,round(at),68),fill='white')
            images[key]=word
        for key,img in images.items():img.save(references/(key+'.png'))
    return spec

if __name__=='__main__':Path(sys.argv[2]).write_text(json.dumps(describe(Path(sys.argv[1]),Path(sys.argv[3]) if len(sys.argv)>3 else None,Path(sys.argv[2]).with_name("play-geometry.json")),separators=(',',':')))
