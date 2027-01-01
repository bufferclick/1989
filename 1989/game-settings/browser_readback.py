"""Exercise the *installed* scene-backed list/detail browser, including a real losing slot.
The extra packs exist only on this disposable fixture. No changes to released packs.
"""
import io
import json
import re
import time
import zipfile

import numpy as np
from PIL import Image


def visible_action(image,rect,light=False):
    # The row divider, sheet edge and Unity scene are not button captions.
    # Require actual dark glyph-height ink around the centre of its own target.
    l,t,u,b=rect;w,h=u-l,b-t
    if w<32 or h<18:return False
    tile=image[t+h//6:b-h//6,l+w//12:u-w//12]
    ys,xs=np.nonzero(np.min(tile,axis=2)>205 if light else np.max(tile,axis=2)<135)
    return bool(len(ys)>=35 and np.ptp(ys)>=7 and np.ptp(xs)>=15 and np.unique(ys).size>=7)


def scene_match(raw, uncovered, *, title=False):
    """A dark fill is not scenery. Match spatial detail in the interior of the
    overlay to the adjacent uncovered Unity room, independent of colour/dimming."""
    def gray(src):return np.asarray(Image.open(io.BytesIO(src)).convert('L').resize((160,80),Image.Resampling.BILINEAR),dtype=float)
    a,b=gray(raw),gray(uncovered);candidates=[]
    # Stay inside the original interior [16:135,10:64]. A row of lettering
    # across a fixed sampling grid hid the room between the lines. Search for
    # the same size room patches at the SAME location in the two captures;
    # a shifted copy, the outside border and overlapping windows don't count.
    for y in range(10,55,2):
        for x in range(16,122,2):
            # Exclude the uncovered title's Shop/achievements, Play/Mod
            # Menu/Quit faces, GRANNY wordmark and sign-in text. Their ink or
            # dark backing rectangles are not evidence of the room either.
            if title and any(x<r and x+14>l and y<b0 and y+10>t0 for l,t0,r,b0 in
                             ((16,0,84,12),(22,35,52,72),(95,2,143,35),(135,54,160,65))):continue
            t=a[y:y+10,x:x+14];u=b[y:y+10,x:x+14]
            if t.std()<3 or u.std()<5:continue
            score=np.mean((t-t.mean())*(u-u.mean()))/(t.std()*u.std())
            if score>.78:candidates.append((score,x,y))
    distinct=[]
    for _,x,y in sorted(candidates,reverse=True):
        if all(abs(i-x)>=14 or abs(j-y)>=10 for i,j in distinct):distinct.append((x,y))
    assert len(distinct)>=4 and max(y for _,y in distinct)-min(y for _,y in distinct)>=10 and max(x for x,_ in distinct)-min(x for x,_ in distinct)>=14,'No matching room detail behind the game page'
    return len(distinct)

def shadows(r):
    with zipfile.ZipFile(r.OUT/'Performance-Stats.roto') as original:
        for i in range(4):
            path=r.D/f'additional-meter-{i}.roto'
            with zipfile.ZipFile(path,'w') as pack:
                for name in original.namelist():
                    raw=original.read(name)
                    if name=='manifest.json':
                        raw=json.dumps(json.loads(raw)|dict(id=f'fixture.meter{i}',title=f'Alternate meter {i}',creator='Device fixture',version='1.0')).encode()
                    pack.writestr(name,raw)
            r.ui.push(path,path.name);r.add(path.name)


def check(r,p,node,click):
    def bounds(n):return tuple(map(int,re.findall(r'-?\d+',n.get('bounds'))))
    def seek(label,pane,down):
        # Never swipe the whole overlay: detail can scroll independently of the list.
        for _ in range(6):
            rows=[n for n in r.ui.tree() if n.get('package')==p];hit=next((n for n in rows if label in (n.get('text'),n.get('content-desc'))),None)
            if hit is not None:return hit
            views=sorted((bounds(n) for n in rows if n.get('class')=='android.widget.ScrollView'),key=lambda box:box[0]);assert len(views)==2,(label,views)
            l,t,u,b=views[pane];lo,hi=t+(b-t)//6,b-(b-t)//6
            assert r.base.foreground()==p;r.shell('input','swipe',*map(str,((l+u)//2,hi if down else lo,(l+u)//2,lo if down else hi,280)))
        return node(label)
    actions={name:bounds(node(name)) for name in ('Settings','Close')}
    deadline=time.monotonic()+4
    while True:
        raw=r.base.snap(p);assert raw;image=np.asarray(Image.open(io.BytesIO(raw)).convert('RGB')).astype('int16');h,w,_=image.shape
        ink={name:visible_action(image,box,light=True) for name,box in actions.items()}
        if all(ink.values()) or time.monotonic()>=deadline:break
        time.sleep(.25)
    (r.OUT/'scene-backed-browser.png').write_bytes(raw)
    assert all(ink.values()),('Accessible but not painted over the room',ink,actions)
    bottom='Alternate meter 0  ·  1.0';winner='Performance Stats  ·  1.2'
    assert not any(n.get('content-desc')==bottom for n in r.ui.tree()),'Expected a library longer than its viewport'
    r.ui.tap(seek(bottom,0,True));seek('FPS and frame time: overridden by Performance Stats',1,True);row=node(bottom);b=row.get('bounds');assert row.get('selected')=='true'
    r.screen('overridden-mod.png');click('Settings');node('Another enabled mod supplies these settings.');click('Back');r.ui.wait(lambda n:n.get('package')==p and n.get('content-desc')==bottom and n.get('selected')=='true' and n.get('bounds')==b)
    r.ui.tap(seek(winner,0,False));seek('FPS and frame time: takes priority over Alternate meter 0',1,True);r.screen('priority-mod.png')
    return dict(paintedActions=ink,scrollRestored=True,loserNamedWinner=True,winnerNamedLoser=True)
