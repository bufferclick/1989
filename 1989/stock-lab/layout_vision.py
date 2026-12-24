"""Measure the game's own white gameplay stick or bright green editor marker in a 1440 x 720 frame."""
import io
from stick_pack import profile
from collections import deque
from PIL import Image

SIZE = (1440, 720)


def image(data):
    with Image.open(io.BytesIO(data)) as view:
        if view.size != SIZE:
            raise ValueError('Unexpected reference viewport')
        return view.convert('RGB')


def point(path):
    return tuple(profile(path)['tap'])


def green_at(view, p):
    x, y = p
    crop = view.crop((x-31, y-31, x+31, y+31))
    return sum(1 for r,g,b in crop.getdata() if g > 180 and g-max(r,b) > 120) > .88 * crop.width * crop.height


def green_marker(view):
    # Only use after the Stock Controls Management screen was matched. A neutral
    # grey disk in the chooser is *not* the bright edit marker. This check is
    # independent of the coordinates in either authored pack.
    small=view.resize((360,180),Image.Resampling.NEAREST)
    pts=[(i%360,i//360) for i,(r,g,b) in enumerate(small.getdata()) if g>=195 and g-max(r,b)>=150]
    if not 950<=len(pts)<=1750:return None
    xs,ys=zip(*pts);w=max(xs)-min(xs)+1;h=max(ys)-min(ys)+1
    if not 43<=w<=49 or not 43<=h<=49:return None
    return [2*(max(xs)+min(xs))+2,2*(max(ys)+min(ys))+2]


def purple_choice(view):
    box = view.crop((814,204,850,238))
    return sum(1 for r,g,b in box.getdata() if r>95 and g<55 and b>150) > .9*box.width*box.height


def white_disk(view, *, full_screen=False):
    # 4px sample grid. Reject non-round furniture or multiple candidates. Absolute
    # white, near-circular filled region and size, not screen difference or just a tap.
    small = view.resize((360,180), Image.Resampling.NEAREST)
    xs,ys=(range(small.width),range(small.height)) if full_screen else (range(10,305),range(65,176))
    mask = { (x,y) for y in ys for x in xs
            if min(small.getpixel((x,y))) >= 230 and max(small.getpixel((x,y)))-min(small.getpixel((x,y))) <= 12 }
    candidates = []
    while mask:
        first=mask.pop();todo=deque([first]);pts=[first]
        while todo:
            x,y=todo.popleft()
            for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if p in mask:
                    mask.remove(p);todo.append(p);pts.append(p)
        if not 820 <= len(pts) <= 1650:
            continue
        xs,ys=zip(*pts);w,h=max(xs)-min(xs)+1,max(ys)-min(ys)+1
        if not (32<=w<=44 and abs(w-h)<=2 and .70<=len(pts)/(w*h)<=.86):
            continue
        candidates.append({'center':[round(2+4*sum(xs)/len(xs)),round(2+4*sum(ys)/len(ys))],
                           'diameterGridPx':[4*w,4*h], 'fill':round(len(pts)/(w*h),3)})
    if len(candidates)!=1:
        raise ValueError(f'Expected one bright gameplay stick, found {len(candidates)}')
    return candidates[0]
