"""Check the user-visible VISUALS button, once, on the verified Options screen. Do not change settings."""
import io
import json
import os
from pathlib import Path
import sys
import time
import traceback
from play_menu import GAME, GAME_HASH, Image, SIZE, adb, capture, foreground, labels_match
from stock_info import sha256

BOXES=((815,222,941,253),(626,25,827,67))  # VISUALS + OPTIONS
REF=Path(__file__).parent/'results/mobile-1.3.3/play-menu/after-play-8s.png'

def run(out):
    assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and adb('shell','getprop','ro.kernel.qemu')=='1'
    parent=json.loads((out/'observation.json').read_text());assert parent['stockSha256']==GAME_HASH and parent['run']==int(os.environ['GITHUB_RUN_ID'])
    assert sha256(REF)=='e957bde961173e565983b0c76c483e02cb01f13a4ef29be95decce104b74ea03'
    ref=Image.open(REF).convert('L');assert ref.size==SIZE;frame=capture();score=labels_match(frame,ref,BOXES) if frame else None
    assert score and foreground()==GAME,'No verified Options + VISUALS labels; no further tap sent'
    w,h=Image.open(io.BytesIO(frame)).size;xy=(round(870*w/1440),round(240*h/720));adb('shell','input','tap',*map(str,xy));time.sleep(4)
    after=capture();assert after,'Game no longer foreground after opening Visuals';f=out/'after-visuals.png';f.write_bytes(after)
    result=dict(stockSha256=GAME_HASH,api=34,source=parent['source'],run=parent['run'],input='One tap on the verified VISUALS button after Play; no setting selected or changed.',tapXY=xy,labelOverlap=score,afterTapSeconds=4,frameSha256=sha256(f),previousFrameSha256=parent['sha256']['after-play-8s.png']);(out/'visuals.json').write_text(json.dumps(result,indent=2)+'\n');print(result)

if __name__=='__main__':
    try:run(Path(sys.argv[1]))
    except Exception:
        print('::error title=Stock Visuals menu::'+' | '.join(traceback.format_exc(limit=4).splitlines())[-2200:].replace('%','%25'),flush=True);raise
