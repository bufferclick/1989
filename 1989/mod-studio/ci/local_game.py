"""Compare the actual Shop balance and colour of matching static Shop pixels, not an
adapter counter or file contents. No stock game data or paid purchases are touched."""
import io,re,time,subprocess
from PIL import Image
import device_test as d

SHOP=d.REFS.parent/'content-menus/shop-12s.png'

def tap(pkg,x,y):
    assert d.foreground()==pkg;d.shell('input','tap',str(x),str(y))

def title(pkg):
    d.get_frame(pkg,'current-title.png',d.REFS/'before-play.png',d.TITLE);time.sleep(.8)

def balance(image):
    im=Image.open(io.BytesIO(image)).convert('L').crop((373,30,465,71)).resize((368,164)).point(lambda p:0 if p>=168 else 255)
    b=io.BytesIO();im.save(b,'PNG');return subprocess.run(['tesseract','stdin','stdout','--psm','7','-c','tessedit_char_whitelist=0123456789'],input=b.getvalue(),capture_output=True,check=True).stdout.decode().strip()

def shop(pkg,label,expected):
    title(pkg);tap(pkg,278,64);b,_=d.get_frame(pkg,label+'.png',SHOP,((181,34,276,72),(665,607,787,664)))
    t=balance(b)
    if expected==0:
        # Compare the stock glyph for zero; OCR sometimes drops a lone italic zero.
        from PIL import ImageChops
        box=(375,33,459,70);glyph=lambda im: im.convert('L').crop(box).point(lambda p:255 if p>=176 else 0,'1')
        a,c=glyph(Image.open(SHOP)),glyph(Image.open(io.BytesIO(b)));u=ImageChops.logical_or(a,c).histogram()[-1]
        assert u>30 and ImageChops.logical_and(a,c).histogram()[-1]/u>.86,('Wrong starting balance',t)
    else:assert t==str(expected),('Actual Shop did not show requested balance',expected,t)
    tap(pkg,168,626);title(pkg);return b

def award(pkg):
    from __main__ import ui
    def node(s):return ui.wait(lambda n:n.get('package')==pkg and s in (n.get('text'),n.get('content-desc')))
    def center(n):
        x,y,u,v=map(int,re.findall(r'\d+',n['bounds']));return ((x+u)//2,(y+v)//2)
    first=center(node('Mod menu'));target=(1150,414);d.shell('input','swipe',*map(str,(*first,*target,500)));time.sleep(.25)
    after=center(node('Mod menu'));assert abs(after[0]-first[0])+abs(after[1]-first[1])>80
    ui.tap(node('Mod menu'));ui.tap(node('+1000 gold'));ui.tap(node('Mod menu'));time.sleep(.6)
    return {'from':first,'to':after,'amount':1000}

def colours(before,on,after):
    # Fixed art: gold balance coin, left and right item art. Exclude animation, overlays,
    # white text, antialiased edges changing between samples and clipped result-only data.
    images=[Image.open(io.BytesIO(frame)).convert('RGB') for frame in (before,on,after)]
    import statistics
    off=[];expected=[];identity=[]
    for x1,y1,x2,y2 in [(301,20,363,79),(230,140,462,411),(969,141,1198,404)]:
        for x in range(x1,x2,2):
            for y in range(y1,y2,2):
                a,b,c=(im.getpixel((x,y)) for im in images)
                if max(abs(p-q) for p,q in zip(a,c))>4:continue
                luma=sum(w*v for w,v in zip((.213,.715,.072),a));ref=[min(255,max(0,2*v-luma)) for v in a]
                if max(abs(v-w) for v,w in zip(a,ref))<20:continue
                off.append(max(abs(p-q) for p,q in zip(a,c)));expected.append(max(abs(p-q) for p,q in zip(b,ref)));identity.append(max(abs(p-q) for p,q in zip(b,a)))
    r=dict(pixels=len(off),off=statistics.median(off),vsDouble=statistics.median(expected),vsUnchanged=statistics.median(identity));assert r['pixels']>250 and r['vsDouble']<8 and r['vsDouble']+12<r['vsUnchanged'],r;return r
