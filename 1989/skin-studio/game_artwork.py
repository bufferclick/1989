"""Read a fully exposed thumbnail in the signed game's library, not an APK asset
or a half-clipped accessibility row at the bottom of the left-hand viewport.
"""
import io,re,time,zipfile
from PIL import Image, ImageChops, ImageStat
from settings_controls import game_control
from browser_readback import visible_action
import numpy as np


class ArtworkMismatch(AssertionError):
    def __init__(self,current,old,rect,size,painted_close):
        self.errors=[current,old];super().__init__('Fast Intro row not painted with current artwork',self.errors,rect,size,{'paintedClose':painted_close})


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
    sz=dp(38);x=l+dp(5);y=(t+b-sz)//2
    def pixels(im):return im.convert('RGB').resize((48,48)).crop((5,5,43,43))
    with Image.open(root/'mod-studio/app/src/main/res/drawable-nodpi/mod_fast_intro.png') as im:ref=pixels(im)
    with zipfile.ZipFile(root/'mods/Fast-Intro.roto') as pack,Image.open(io.BytesIO(pack.read('overlay/app/icon.png'))) as im:old=pixels(im)
    def error(tile,reference):return round(sum(ImageStat.Stat(ImageChops.difference(tile,reference)).mean)/3,2)
    close=bounds(game_control(r,p,'Close'));end=time.monotonic()+5;matches=0
    while True:
        raw=r.base.snap(p);assert raw
        with Image.open(io.BytesIO(raw)) as im:
            rgb=im.convert('RGB');painted=visible_action(np.asarray(rgb),close,light=True);actual=rgb.crop((x,y,x+sz,y+sz)).resize((48,48))
        tile=actual.crop((5,5,43,43));current,previous=error(tile,ref),error(tile,old)
        matches=matches+1 if painted and current<20 and current+8<previous else 0
        if matches>=2 or time.monotonic()>=end:break
        time.sleep(.25)
    (r.OUT/'fast-intro-game-row.png').write_bytes(raw);actual.save(r.OUT/'fast-intro-game-icon.png')
    if matches<2:raise ArtworkMismatch(current,previous,(l,t,u,b),sz,painted)
    print(f'::notice title=Installed Fast Intro artwork::Matched the full game row ({sz}px art). Mean RGB error: {current} current, {previous} former launcher icon.',flush=True)
    return [current,previous]
