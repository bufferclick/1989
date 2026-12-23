"""Follow the visible page arrows; look at the item chooser endpoints and the screen after Game Tips.
No purchases, unlocks, account, entered codes or external app interactions.
"""
import io
import json
import os
from pathlib import Path
import sys
import time
import traceback
from PIL import Image
from content_menus import OPTIONS, REFS, SIZE, adb, capture, foreground, labels_match, sha256, tap_button
from stock_surface import GAME, cold, install_stock

PAGES=REFS.parent/'content-menus'
SPECS={
    'shop':(PAGES/'shop-12s.png',((179,28,282,73),(1350,287,1410,350)),(1380,317)),
    'achievements':(PAGES/'achievements-12s.png',((85,23,381,65),(1354,17,1406,68)),(1380,42)),
    'tips':(PAGES/'continue-12s.png',((85,53,440,111),(689,626,915,690)),(806,657)),
    'preset':(REFS/OPTIONS,((1061,376,1351,414),(1108,420,1304,449)),(1295,433))
}

def checked_tap(key, expected_hash):
    path,boxes,(x,y)=SPECS[key];assert sha256(path)==expected_hash;ref=Image.open(path).convert('L');assert ref.size==SIZE
    end=time.monotonic()+20
    while time.monotonic()<end:
        b=capture();scores=labels_match(b,ref,boxes) if b else None
        if scores:
            w,h=Image.open(io.BytesIO(b)).size; xy=[round(x*w/SIZE[0]),round(y*h/SIZE[1])]
            assert foreground()==GAME;adb('shell','input','tap',*map(str,xy));return {'button':key,'tapXY':xy,'overlap':scores}
        time.sleep(1)
    raise ValueError(f'{key}: reviewed control not matched; no tap')

def run(apk,out):
    game=install_stock(apk);out.mkdir(parents=True,exist_ok=False)
    prior=json.loads((PAGES/'menus.json').read_text());assert prior['game']==game
    record={'game':game,'api':34,'source':os.environ['GITHUB_SHA'],'run':int(os.environ['GITHUB_RUN_ID']),'priorRun':prior['run'],'steps':[]}
    def sample(name,step):
        frame=capture();step['foreground']=foreground();assert frame and step['foreground']==GAME
        step['frame']=name+'.png';(out/step['frame']).write_bytes(frame);record['steps'].append(step)
    for branch in ('shop','achievements'):
        cold();tap_button(branch,out,'open-'+branch);time.sleep(2);pin=prior['sha256'][branch+'-12s.png']
        for page in (2,3,4):
            # Stable header AND visually matched navigation arrow before every tap, never the BUY rows.
            step=checked_tap(branch,pin);time.sleep(3);sample(f'{branch}-{page}',step)
    cold();tap_button('play',out,'open-options');step=checked_tap('preset','e957bde961173e565983b0c76c483e02cb01f13a4ef29be95decce104b74ea03');time.sleep(3);sample('preset-end',step)
    cold();tap_button('play',out,'open-play');tap_button('continue',out,'open-tips');step=checked_tap('tips',prior['sha256']['continue-12s.png']);t=time.monotonic()
    for n in (15,50):
        time.sleep(max(0,t+n-time.monotonic()));sample(f'after-tips-{n}',dict(step,sampleSeconds=n))
    record['sha256']={f.name:sha256(f) for f in sorted(out.glob('*.png'))};(out/'catalog.json').write_text(json.dumps(record,indent=2)+'\n');print(record)
if __name__=='__main__':
    try:run(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception:
        print('::error title=Catalog pages::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-2300:].replace('%','%25'),flush=True);raise
