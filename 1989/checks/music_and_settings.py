"""Two leads found on the actual game screens. Observe the card artwork and the in-game gear.
Use only after the three title captures, with the File Desk offer retired. Never touch a BUY button.
"""
import io
import json
import os
from pathlib import Path
import sys
import time
from PIL import Image
from catalog_pages import PAGES, checked_tap
from content_menus import REFS, SIZE, capture, foreground, labels_match, sha256, tap_button
from stock_surface import GAME, GAME_HASH, adb, cold
from public_folders import public_directories

CAT=REFS.parent/'catalog-pages'
TARGETS={
    'music':('shop-2.png',((900,438,1291,480),(179,28,282,73)), (1090,289)),  # artwork, not the purchase control at y=528
    'gear':('after-tips-50.png',((32,32,94,92),(136,96,194,228)), (62,63)),
}

def open_target(key,out):
    filename,boxes,point=TARGETS[key];refpath=CAT/filename
    assert sha256(refpath)==json.loads((CAT/'catalog.json').read_text())['sha256'][filename]
    ref=Image.open(refpath).convert('L');assert ref.size==SIZE
    limit=time.monotonic()+(125 if key=='gear' else 18)
    while time.monotonic()<limit:
        b=capture();score=labels_match(b,ref,boxes) if b else None
        if score:break
        time.sleep(2)
    else:return {'result':'Controls not matched. No tap sent.','foreground':foreground()}
    (out/(key+'-before-ui.png')).write_bytes(b)
    w,h=Image.open(io.BytesIO(b)).size;xy=[round(point[0]*w/SIZE[0]),round(point[1]*h/SIZE[1])];assert foreground()==GAME
    adb('shell','input','tap',*map(str,xy));began=time.monotonic();rows=[]
    for n in (2,6):
        time.sleep(max(0,began+n-time.monotonic()));b=capture();pkg=foreground();row={'seconds':round(time.monotonic()-began,2),'foreground':pkg}
        if b and pkg==GAME:
            f=f'{key}-{n}-ui.png';(out/f).write_bytes(b);row['frame']=f
        rows.append(row)
    return {'result':'Tapped reviewed public control','tapXY':xy,'overlap':score,'samples':rows}

def run(out):
    parent=json.loads((out/'comparison.json').read_text());assert parent['run']==int(os.environ['GITHUB_RUN_ID']) and parent['game']['sha256']==GAME_HASH and len(parent['conditions'])==3
    at_title=public_directories()
    prior=json.loads((PAGES/'menus.json').read_text());cold();tap_button('shop',out,'enter-shop');checked_tap('shop',prior['sha256']['shop-12s.png']);music=open_target('music',out)
    cold();tap_button('play',out,'enter-options');tap_button('continue',out,'enter-tips');checked_tap('tips',prior['sha256']['continue-12s.png']);gear=open_target('gear',out)
    after=public_directories()
    record={'publicFolderScope':'Non-hidden shared folders, depth 1–2, no Android. Compared after third title vs after entering the room/settings.', 'beforePublicDirectoryCount':len(at_title),'directoriesAdded':sorted(after-at_title),'directoriesRemoved':sorted(at_title-after),'stockSha256':GAME_HASH,'run':parent['run'],'source':parent['source'],'music':music,'gear':gear,'sha256':{p.name:sha256(p) for p in sorted(out.glob('*-ui.png'))}};(out/'follow-up.json').write_text(json.dumps(record,indent=2)+'\n');print(record)
if __name__=='__main__':run(Path(sys.argv[1]))
