"""Measure the game's own white gameplay stick or bright green editor marker in a 1440 x 720 frame."""
import io
import json
from collections import deque
from PIL import Image

SIZE = (1440, 720)


def image(data):
    with Image.open(io.BytesIO(data)) as view:
        if view.size != SIZE:
            raise ValueError('Unexpected reference viewport')
        return view.convert('RGB')


def point(path):
    spec = json.loads(path.read_text())
    if set(spec) != {'type', 'reference', 'tap'} or spec['type'] != 'stock-lab/stick-tap-v1' or spec['reference'] != list(SIZE):
        raise ValueError('Invalid lab touch profile')
    p = spec['tap']
    if not isinstance(p, list) or len(p) != 2 or any(type(n) is not int for n in p):
        raise ValueError('Expected two integer screen coordinates')
    # Non-button area of the reviewed editor. Cannot click Reset, Back or another control.
    if not (270 <= p[0] <= 670 and 365 <= p[1] <= 550):
        raise ValueError('Position outside reviewed editor area')
    return tuple(p)


def green_at(view, p):
    x, y = p
    crop = view.crop((x-31, y-31, x+31, y+31))
    return sum(1 for r,g,b in crop.getdata() if g > 180 and g-max(r,b) > 120) > .88 * crop.width * crop.height


def purple_choice(view):
    box = view.crop((814,204,850,238))
    return sum(1 for r,g,b in box.getdata() if r>95 and g<55 and b>150) > .9*box.width*box.height


def white_disk(view):
    # 4px sample grid. Reject non-round furniture or multiple candidates. Absolute
    # white, near-circular filled region and size, not screen difference or just a tap.
    small = view.resize((360,180), Image.Resampling.NEAREST)
    mask = { (x,y) for y in range(65,176) for x in range(10,305)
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
