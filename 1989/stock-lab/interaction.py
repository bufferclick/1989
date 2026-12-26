"""Observe the actual stock UI DURING a held press and inside the controls editor, not only after taps."""
import io
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path
from PIL import Image
from public_assets import HERE, inventory
from catalog_pages import PAGES, checked_tap
from content_menus import REFS, SIZE, capture, foreground, labels_match, sha256, tap_button
from layout_menu import guard
from music_and_settings import CAT, open_target
from stock_surface import GAME, adb, cold, install_stock

MENU = REFS.parent/'layout-menu/layout-after-7s.png'

def snap(out,name):
    b=capture()
    if not b or foreground()!=GAME:raise RuntimeError(f'{name}: no foreground stock image')
    (out/name).write_bytes(b);return b

def wait_match(path,boxes,timeout=20):
    with Image.open(path) as im:ref=im.convert('L')
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        b=capture();scores=labels_match(b,ref,boxes) if b else None
        if scores and foreground()==GAME:return b,scores
        time.sleep(.7)
    raise RuntimeError(f'Expected screen not matched ({path.name}); no input')

def hold(out,name,point):
    ref=CAT/'shop-2.png';assert sha256(ref)=='cedab17f46b84d0e5a8911e7b8bf7e423dcfd95db401cddf34935e5f21f8d5c9'
    b,score=wait_match(ref,((900,438,1291,480),(179,28,282,73)));assert Image.open(io.BytesIO(b)).size==SIZE
    x,y=point
    if y>=480:raise ValueError('Not a safe card-art or caption coordinate')
    (out/(name+'-before.png')).write_bytes(b)
    began=time.monotonic()
    # A single bounded ordinary touchscreen press, automatically released by Android. No BUY control.
    with subprocess.Popen(['adb','shell','input','swipe',str(x),str(y),str(x),str(y),'7000']) as press:
        time.sleep(1.3);snap(out,name+'-held.png');held=time.monotonic()-began
        if press.poll() is not None or held>=6.8:raise RuntimeError('Missed held interval; not a tooltip sample')
        if press.wait(timeout=12)!=0:raise RuntimeError('Android press failed')
    time.sleep(.8);snap(out,name+'-released.png');return {'point':point,'labelMatch':score,'heldSampleAtSec':round(held,2),'holdMilliseconds':7000}

def room(out):
    cold();tap_button('play',out,'play');tap_button('continue',out,'continue');prior=json.loads((PAGES/'menus.json').read_text());checked_tap('tips',prior['sha256']['continue-12s.png'])
    return wait_match(CAT/'after-tips-50.png',((32,32,94,92),(136,96,194,228)),125)

def editor(out):
    opened=open_target('gear',out);assert opened['result'].startswith('Tapped')
    guard('layout')
    assert sha256(MENU)=='772fab21de3b31cb79142c1e9579c62237dd5f03ee2d6a0e431cb8adf0aef3fd'
    return wait_match(MENU,((563,126,883,166),(30,625,170,681)))

def run(apk,out):
    info=install_stock(apk);out.mkdir(parents=True,exist_ok=False);meta=inventory(apk)
    prior=json.loads((PAGES/'menus.json').read_text());cold();tap_button('shop',out,'shop');checked_tap('shop',prior['sha256']['shop-12s.png'])
    holds={key:hold(out,key,xy) for key,xy in [('music-art',(1090,289)),('music-caption',(1089,460))]}
    b,_=room(out);(out/'real-hud.png').write_bytes(b)
    b,scores=editor(out);(out/'chooser.png').write_bytes(b)
    im=Image.open(io.BytesIO(b)).convert('RGB');assert im.size==SIZE
    patch=im.crop((814,204,850,238));assert sum(1 for r,g,bl in patch.getdata() if r>95 and g<55 and bl>150)>.9*patch.width*patch.height,'Stick icon absent; no tap'
    assert foreground()==GAME;adb('shell','input','tap','832','221');time.sleep(2);snap(out,'stick-editor.png')
    record={'experiment':'interaction','run':int(os.environ['GITHUB_RUN_ID']),'source':os.environ['GITHUB_SHA'],'game':info,'inventory':meta,'holds':holds,'chooserMatch':scores,'selected':'purple movement-stick icon','controlMoved':False,
            'scope':'Fresh stock API 34; no helper installed, purchase, code hook, private directory or change to game package.'}
    record['sha256']={p.name:sha256(p) for p in sorted(out.glob('*.png'))};(out/'record.json').write_text(json.dumps(record,indent=2)+'\n')

if __name__=='__main__':
    try:run(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception:
        print('::error title=Interaction experiment::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-2400:].replace('%','%25'),flush=True);raise
