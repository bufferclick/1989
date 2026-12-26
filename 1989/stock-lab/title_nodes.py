"""On fresh stock 1.3.3, target the two actual title widgets, not the version label or a mock.
Test a direct tap/long press for a player edit/picker surface. A matched PLAY tap is the positive
control. No file offer, typed text, account interaction or app modification in this experiment.
"""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from PIL import Image
from interaction import GAME, REFS, SIZE, adb, capture, foreground, labels_match, sha256, tap_button, wait_match
from stock_surface import cold, install_stock

MAP = REFS.parent/'title-map/contracts.json'
TITLE = REFS/'before-play.png'
LOGO = ((878,51,1248,225),(1103,238,1248,296))
BELOW = (880,298,1251,364)
PICKERS = {'com.android.documentsui','com.google.android.documentsui'}


def load_map():
    if sha256(MAP)!='65c9d9480e7aed364c4bc881e43b31fcd48fb9b99160bf2d196018721d64f290':raise ValueError('Title report changed')
    r=json.loads(MAP.read_text());rows=r['widgetMap']['level0']['titleCandidates']
    if not any(x['group']==['UI','FirstPart','GrannyText'] and x.get('assetDescriptorName')=='GrannyText' and x['kind']=='Image' for x in rows):raise ValueError('No title image in report')
    if not any(x['group']==['UI','FirstPart','LegacyText'] and x.get('label')=='LEGACY' and x['kind']=='TextMeshProUGUI' for x in rows):raise ValueError('No static Legacy label in report')
    return {'run':int(r['run']),'reportSha256':sha256(MAP),'stockSha256':r['stockSha256']}


def glyph(b,mark):
    with Image.open(io.BytesIO(b)) as im:
        if im.size!=SIZE:raise ValueError('Viewport changed; no input')
        g=im.convert('L');x,y=mark
        valid=[(i,j) for i in range(x-9,x+10) for j in range(y-9,y+10) if g.getpixel((i,j))>=230]
        if not valid:raise ValueError('No bright title glyph at reviewed location')
    return min(valid,key=lambda p:(p[0]-x)**2+(p[1]-y)**2)


def collect_frame():
    start=time.monotonic();pkg=foreground()
    if pkg==GAME:b=capture()
    elif pkg in PICKERS:
        b=subprocess.check_output(['adb','exec-out','screencap','-p'],timeout=12)
        if foreground()!=pkg:b=None
    else:b=None
    return pkg,b,start,time.monotonic()


def store(out,name,sample,ref,since):
    pkg,b,start,end=sample;r={'foreground':pkg,'captureIntervalSec':[round(start-since,2),round(end-since,2)],'frame':None}
    if not b:return r
    (out/name).write_bytes(b);r['frame']=name
    if pkg==GAME:
        r['titleLetterOverlap']=labels_match(b,ref,LOGO)
        with Image.open(io.BytesIO(b)) as im:
            if im.size==SIZE:
                pixels=im.convert('L').crop(BELOW).point(lambda p:255 if p>=175 else 0,'1');r['brightPixelsBelowTitle']=pixels.histogram()[-1]
    return r


def original():
    cold();return wait_match(TITLE,LOGO+((258,348,426,432),(268,552,389,604)),timeout=125)[0]


def main(apk,out):
    mapping=load_map();info=install_stock(apk);out.mkdir(parents=True,exist_ok=False)
    if mapping['stockSha256']!=info['sha256'] or sha256(TITLE)!='aaf4167d1d7f0f2820c1b1088a733a9e8788ebe64ad78d38d095bee70cf5f6f9':raise ValueError('Inputs do not match reviewed stock')
    with Image.open(TITLE) as im:ref=im.convert('L')
    record={'experiment':'title','run':int(os.environ['GITHUB_RUN_ID']),'source':os.environ['GITHUB_SHA'],'api':34,'game':info,'map':mapping,'belowTitleRect':BELOW,'samples':{},
            'scope':'Direct touch on identified stock title widgets. This does not change the APK, apply a pack or rule out other game events.'}
    base=original();(out/'title-before.png').write_bytes(base);p=glyph(base,(1075,142));record['logoTap']=p
    if foreground()!=GAME:raise RuntimeError('No game; tap withheld')
    began=time.monotonic();adb('shell','input','tap',*map(str,p));time.sleep(.85)
    record['samples']['logoEarly']=store(out,'granny-early.png',collect_frame(),ref,began)
    time.sleep(max(0,began+6-time.monotonic()));record['samples']['logoSettled']=store(out,'granny-after.png',collect_frame(),ref,began)
    base=original();p=glyph(base,(1118,266));record['legacyPress']=p;record['holdMs']=7000
    if foreground()!=GAME:raise RuntimeError('No game; press withheld')
    began=time.monotonic()
    with subprocess.Popen(['adb','shell','input','swipe',str(p[0]),str(p[1]),str(p[0]),str(p[1]),'7000']) as proc:
        time.sleep(1.1);sample=collect_frame()
        if proc.poll() is not None or sample[3]-began>=6.8:raise RuntimeError('No reliable held sample')
        record['samples']['legacyDuring']=store(out,'legacy-held.png',sample,ref,began)
        if proc.wait(timeout=10):raise RuntimeError('Touch command failed')
    time.sleep(1);record['samples']['legacyRelease']=store(out,'legacy-released.png',collect_frame(),ref,began)
    time.sleep(3);record['samples']['legacySettled']=store(out,'legacy-after.png',collect_frame(),ref,began)
    # Keep the control independent even if a title interaction actually opened a picker.
    original();record['positiveControl']=tap_button('play',out,'working-play');b,scores=wait_match(REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)))
    (out/'working-options.png').write_bytes(b);record['positiveControl'].update(optionsOverlap=scores,foreground=foreground())
    record['sha256']={p.name:sha256(p) for p in sorted(out.glob('*.png'))};(out/'record.json').write_text(json.dumps(record,indent=2)+'\n')

if __name__=='__main__':
    try:main(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception:
        print('::error title=Stock title controls::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-2200:].replace('%','%25'),flush=True);raise
