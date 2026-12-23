"""Look for a public layout import/export in Controls Positioning and read the title version label.
Fresh stock game; don't move controls, accept links, enter text or change a setting.
"""
import io
import json
import os
from pathlib import Path
import sys
import time
import traceback
from PIL import Image, ImageChops, ImageStat
from catalog_pages import PAGES, checked_tap
from content_menus import REFS, TITLE, PINS, SIZE, capture, foreground, labels_match, sha256, tap_button
from music_and_settings import open_target
from stock_surface import GAME, adb, cold, install_stock

GEAR=REFS.parent/'file-desk/gear-6-ui.png'

def guard(key):
    version=key=='version';path=REFS/TITLE if version else GEAR
    assert sha256(path)==(PINS[TITLE] if version else '5cf1dfc216edffc2ff01f0d66574ac338d9a75fe1f4eca248719b3770169eb73')
    ref=Image.open(path).convert('L');assert ref.size==SIZE
    boxes=((258,348,426,432),(268,552,389,604)) if version else ((594,365,852,400),(645,54,803,102))
    end=time.monotonic()+(130 if version else 18)
    while time.monotonic()<end:
        b=capture();scores=labels_match(b,ref,boxes) if b else None
        if scores:
            im=Image.open(io.BytesIO(b)); xy=(46,20) if version else (719,383);w,h=im.size
            if version:
                # The small version string is purple, not white like PLAY. Verify that patch too.
                region=(21,10,75,32);v=im.convert('L').resize(SIZE,Image.Resampling.BILINEAR).crop(region)
                if ImageStat.Stat(ImageChops.difference(v,ref.crop(region))).mean[0]>4:time.sleep(1);continue
            xy=[round(xy[0]*w/SIZE[0]),round(xy[1]*h/SIZE[1])];assert foreground()==GAME;adb('shell','input','tap',*map(str,xy));return xy,scores
        time.sleep(2)
    raise ValueError(key+': reviewed control not matched; no tap')

def observe(key,out):
    xy,scores=guard(key);began=time.monotonic();samples=[]
    for sec in (2,7):
        time.sleep(max(0,began+sec-time.monotonic()));b=capture();pkg=foreground();s={'foreground':pkg,'seconds':round(time.monotonic()-began,2)}
        if b and pkg==GAME:
            name=f'{key}-after-{sec}s.png';(out/name).write_bytes(b);s['frame']=name
        samples.append(s)
    return {'tapXY':xy,'overlap':scores,'samples':samples}

def run(apk,out):
    info=install_stock(apk);out.mkdir(parents=True,exist_ok=False);cold();version=observe('version',out)
    cold();tap_button('play',out,'enter-options');tap_button('continue',out,'enter-tips');prior=json.loads((PAGES/'menus.json').read_text());checked_tap('tips',prior['sha256']['continue-12s.png'])
    opened=open_target('gear',out);assert opened['result'].startswith('Tapped')
    layout=observe('layout',out);r={'run':int(os.environ['GITHUB_RUN_ID']),'source':os.environ['GITHUB_SHA'],'api':34,'game':info,'version':version,'gear':opened,'layout':layout,'sha256':{p.name:sha256(p) for p in sorted(out.glob('*.png'))}};(out/'surfaces.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
if __name__=='__main__':
    try:run(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception:
        print('::error title=Layout check::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-2400:].replace('%','%25'),flush=True);raise
