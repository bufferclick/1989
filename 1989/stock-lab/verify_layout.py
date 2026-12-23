"""Replay the ROTO-HUD proof offline. No device input. Independently measure each PNG
from horizontal/vertical white chords, not the producer's downsampled connected components.
Run: python verify_layout.py <directory containing collected ROTO-run evidence>
"""
from itertools import groupby
import json
import math
from pathlib import Path
import sys
from PIL import Image
from stick_pack import HERE, profile, require
from interaction import GAME, REFS, labels_match, sha256
from stock_surface import CERT,GAME_HASH

FILES=('01-original.png','02-profile-a.png','cold-between.png','03-profile-b.png','04-restored.png')


def chord_center(path):
    with Image.open(path) as im:
        require(im.size==(1440,720),'Unexpected frame size')
        # Pillow channel AND (near white), no inference from background frame deltas.
        from PIL import ImageChops
        r,g,b=im.convert('RGB').split();bright=ImageChops.darker(ImageChops.darker(r,g),b).point(lambda x:255 if x>=245 else 0)
    a=bright.load();candidates=set()
    for y in range(275,685,4):
        x=35
        for lit,group in groupby(bright.crop((35,y,1205,y+1)).tobytes()):
            n=sum(1 for _ in group)
            if lit and 148<=n<=164:
                cx=x+(n-1)//2;top=bottom=y
                while top>0 and a[cx,top-1]:top-=1
                while bottom<719 and a[cx,bottom+1]:bottom+=1
                cy=(top+bottom)//2;h=bottom-top+1
                if 148<=h<=164 and abs(cy-y)<=6 and all(a[cx+dx,cy+dy] for dx,dy in [(-50,0),(50,0),(0,-50),(0,50),(-40,-40),(40,40)]) and not any(a[cx+dx,cy+dy] for dx,dy in [(-67,-67),(67,-67),(-67,67),(67,67)]):
                    candidates.add((cx,cy))
            x+=n
    require(bool(candidates),'No independent bright disk match')
    xs,ys=zip(*candidates);require(max(xs)-min(xs)<=3 and max(ys)-min(ys)<=3,'Ambiguous bright disk matches')
    return [round(sum(xs)/len(xs)),round(sum(ys)/len(ys))]


def verify(folder):
    record=json.loads((folder/'record.json').read_text());proof=json.loads((folder/'provenance.json').read_text());game=record['game']
    require(record['experiment']=='layout' and record['run']==proof['run'] and record['source']==proof['source'] and sha256(folder/'record.json')==proof['sha256']['record.json'],'Source or record mismatch')
    require((game['sha256'],game['package'],game['versionName'],game['versionCode'],game['signerSha256'])==(GAME_HASH,GAME,'1.3.3',1,[CERT]),'Wrong game')
    with Image.open(REFS.parent/'held-controls/real-hud.png') as im:ref=im.convert('L')
    require([s['frame'] for s in record['states']]==list(FILES),'Unexpected order or missing state')
    coords={};points=[]
    for state,f in zip(record['states'],FILES):
        path=folder/f;require(sha256(path)==proof['sha256'][f]==record['sha256'][f] and state['foreground']==GAME,'Bad frame or foreground')
        require(labels_match(path.read_bytes(),ref,((32,32,94,92),(136,96,194,228))),'Gameplay HUD witnesses not present')
        coords[f]=chord_center(path);require(math.dist(coords[f],state['center'])<=3,'Independent center disagreement')
        if f in ('02-profile-a.png','03-profile-b.png'):
            name='Left-Middle.roto' if f.startswith('02') else 'Low-Middle.roto';pack=HERE/'packs'/name;parsed=profile(pack);points.append(parsed['tap'])
            require(state['profile']==name and state['profileSha256']==sha256(pack) and state['decodedInput']==parsed,'Pack provenance mismatch')
    original,a,cold,b,restored=coords.values();delta=lambda p,q:[y-x for x,y in zip(p,q)]
    require(min(math.dist(original,a),math.dist(original,b),math.dist(a,b))>55 and math.dist(original,restored)<=8,'No reversal')
    require(math.dist(delta(a,b),delta(*points))<=12,'Authored displacement mismatch')
    require([e['tap'] for e in record['events'] if e.get('control')=='Position the selected stick']==points and sum(e.get('restoredSensor') is True for e in record['events'])==2,'Input sequence mismatch')
    return {'run':proof['run'],'frames':coords,'requestedDelta':delta(*points),'measuredDelta':delta(a,b),'AWithin8pxAfterColdLaunch':math.dist(cold,a)<=8,'resetWithin8px':math.dist(original,restored)<=8,
            'scope':'Independent full-resolution bright-disk measurement of collected gameplay PNGs. The test driver consumed the ROTO files, not the game.'}

if __name__=='__main__':print(json.dumps(verify(Path(sys.argv[1])),indent=2))
