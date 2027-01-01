"""Read a fully exposed thumbnail in the signed game's library, not an APK asset
or a half-clipped accessibility row at the bottom of the left-hand viewport.
"""
import io,re,time,zipfile
from PIL import Image, ImageChops, ImageStat
from settings_controls import game_control


def bounds(n):return tuple(map(int,re.findall(r'-?\d+',n.get('bounds'))))


def fast_intro(r,p,root):
    density=[int(v) for v in re.findall(r'(?m)^(?:Physical|Override) density:\s*(\d+)\s*$',r.shell('wm','density'))][-1]/160
    dp=lambda x:int(x*density+.5)
    label='Fast Intro mod  ·  3.2';game_control(r,p,label)
    for _ in range(5):
        nodes=[n for n in r.ui.tree() if n.get('package')==p];tile=next(n for n in nodes if n.get('content-desc')==label)
        l,t,u,b=bounds(tile);left,top,right,bottom=min((bounds(n) for n in nodes if n.get('class')=='android.widget.ScrollView' and bounds(n)[0]<=l<bounds(n)[2]),key=lambda box:box[2]-box[0]);assert left<=l<u<=right
        if t>top+1 and b<bottom-1 and b-t>=dp(54):break
        assert r.base.foreground()==p and bottom-top>dp(80)
        # Slide inside the list, not on the independently scrolling details page.
        mid=(top+bottom)//2;delta=((b+t)//2-mid);y1=mid+delta//2;y2=y1-delta
        r.shell('input','swipe',str((left+right)//2),str(y1),str((left+right)//2),str(y2),'430');time.sleep(.45)
    else:raise AssertionError(('Missing complete Fast Intro tile',l,t,u,b,top,bottom))
    raw=r.base.snap(p);assert raw;(r.OUT/'fast-intro-game-row.png').write_bytes(raw)
    sz=dp(38);x=l+dp(5);y=(t+b-sz)//2
    with Image.open(io.BytesIO(raw)) as im:actual=im.convert('RGB').crop((x,y,x+sz,y+sz)).resize((48,48))
    actual.save(r.OUT/'fast-intro-game-icon.png')
    def error(im):return round(sum(ImageStat.Stat(ImageChops.difference(actual,im.convert('RGB').resize((48,48))).crop((5,5,43,43))).mean)/3,2)
    with Image.open(root/'mod-studio/app/src/main/res/drawable-nodpi/mod_fast_intro.png') as ref:current=error(ref)
    with zipfile.ZipFile(root/'mods/Fast-Intro.roto') as pack, Image.open(io.BytesIO(pack.read('overlay/app/icon.png'))) as ref:previous=error(ref)
    assert current<20 and current+8<previous,('Wrong in-game icon',current,previous,(l,t,u,b),sz)
    print(f'::notice title=Installed Fast Intro artwork::Matched the full game row ({sz}px art). Mean RGB error: {current} current, {previous} former launcher icon.',flush=True)
    return [current,previous]
