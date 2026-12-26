"""Match the *value* in the stock FPS caption, not just its shared heading or the rail.
Templates are thresholded Visuals frames from the clean stock API 34 survey (see captions.json).
"""
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image, ImageChops

FIX=Path(__file__).resolve().parents[1]/'checks/results/mobile-1.3.3/frame-limits'

def overlap(a,b):
    inter=ImageChops.logical_and(a,b).histogram()[-1];union=ImageChops.logical_or(a,b).histogram()[-1]
    return inter/union if union else 0.

def read_limit(frame):
    spec=json.loads((FIX/'captions.json').read_bytes());box=spec['box']
    if list(frame.size)!=spec['frame']:raise ValueError('Wrong viewport for FPS control')
    im=frame.convert('L');crop=im.crop(box);masks=[crop.point(lambda v:255 if v>=k else 0,'1') for k in (160,182,200)]
    # Use the right-hand value as well as the full caption. "FPS Limit (120)" and
    # "FPS Limit (144)" share nearly all their letters, but aren't the same setting.
    scores=[]
    for row in spec['stops']:
        path=FIX/row['mask']
        if sha256(path.read_bytes()).hexdigest()!=row['maskSha256']:raise ValueError('Unexpected stock control image')
        with Image.open(path) as a:
            vbox=(174,0,a.width,a.height);value=a.crop(vbox);best=0.
            for m in masks:
                for dx in (-2,-1,0,1,2):
                    for dy in (-1,0,1):
                        other=ImageChops.offset(m,dx,dy);best=max(best,min(overlap(a,other),overlap(value,other.crop(vbox))))
        scores.append((best,row))
    (score,chosen),(runner_up,_)=sorted(scores,key=lambda v:-v[0])[:2]
    xs=[x for x in range(900,1140) if min(im.getpixel((x,y)) for y in (376,391))>=229]
    # limit_control.py checked <12 px from the TAP on all six frames. Near an end
    # the handle stops one radius inside the track; it need not center on that tap.
    # Adjacent taps are >=40 px apart, so the six permitted regions are disjoint.
    if score<.58 or score-runner_up<.08 or not 4<=len(xs)<=25 or abs((min(xs)+max(xs))/2-chosen['tapX'])>=12:
        raise ValueError(f'Unverified FPS setting (caption {score:.2f}, next {runner_up:.2f}, handle {xs})')
    return chosen['caption'],round(score,3)
