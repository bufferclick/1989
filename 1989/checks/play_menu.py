"""One public-UI question: what does the visible PLAY button open in the pinned stock release?
On a clean emulator only. No game instrumentation or interaction past that single button.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from PIL import Image, ImageChops
from public_folders import GAME, adb
from released_menu import GAME_HASH, foreground, ready_home
from stock_info import LISTED_BYTES, inspect

REF = Path(__file__).parent/'results/mobile-1.3.3/v26.8/02-enabled-108.png'
SIZE = (1440,720)


def labels_match(frame, reference):
    with Image.open(io.BytesIO(frame)) as image:
        if abs(image.width/image.height-2)>.015:return None
        view=image.convert('L').resize(SIZE,Image.Resampling.BILINEAR)
    scores=[]
    for box in [(258,348,426,432),(268,552,389,604)]:  # White PLAY and QUIT lettering, not the animated background
        a=reference.crop(box).point(lambda p:255 if p>=175 else 0,'1'); best=0
        assert a.histogram()[-1]>400, "Reference button lettering not found"
        for dx in range(-4,5,2):
            for dy in range(-4,5,2):
                x,y,xx,yy=box;b=view.crop((x+dx,y+dy,xx+dx,yy+dy)).point(lambda p:255 if p>=175 else 0,'1')
                u=ImageChops.logical_or(a,b).histogram()[-1]; i=ImageChops.logical_and(a,b).histogram()[-1]; best=max(best,i/max(1,u))
        scores.append(round(best,3))
    return scores if min(scores)>.76 else None


def capture():
    if foreground()!=GAME:return None
    b=subprocess.check_output(['adb','exec-out','screencap','-p'],timeout=12)
    return b if b.startswith(b'\x89PNG\r\n\x1a\n') and foreground()==GAME else None


def run(apk, out):
    assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and adb('shell','getprop','ro.kernel.qemu')=='1' and adb('shell','getprop','ro.build.version.sdk')=='34'
    assert not adb('shell','pm','list','packages',GAME) and not adb('shell','pm','list','packages','app.buffer.n1989')
    tools=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0';game=inspect(tools/'aapt',tools/'apksigner',apk)
    assert (game['sha256'],game['bytes'],game['package'],game['versionName'], game['launcher'])==(GAME_HASH,LISTED_BYTES,GAME,'1.3.3','com.unity3d.player.UnityPlayerActivity')
    adb('shell','wm','size','720x1440');adb('shell','wm','density','288');adb('shell','settings','put','secure','immersive_mode_confirmations','confirmed')
    adb('shell','svc','power','stayon','true');adb('shell','settings','put','system','screen_off_timeout','600000');adb('shell','input','keyevent','KEYCODE_WAKEUP');adb('shell','wm','dismiss-keyguard');ready_home()
    assert 'Success' in adb('install',str(apk),timeout=180);ready_home();start=time.monotonic()
    assert 'Status: ok' in adb('shell','am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000','-n',GAME+'/'+game['launcher'],timeout=90)
    ref=Image.open(REF).convert('L');assert ref.size==SIZE;out.mkdir(parents=True,exist_ok=True)
    while time.monotonic()-start<125:
        frame=capture();scores=labels_match(frame,ref) if frame else None
        if scores:break
        time.sleep(4)
    else:raise RuntimeError('Reviewed PLAY and QUIT labels not matched in the foreground game; no tap sent.')
    (out/'before-play.png').write_bytes(frame);w,h=Image.open(io.BytesIO(frame)).size;xy=(round(w*340/1440),round(h*390/720))
    remote='/sdcard/stock-play-menu-check.mp4';began=time.monotonic()
    with subprocess.Popen(['adb','shell','screenrecord','--size','960x480','--bit-rate','1800000','--time-limit','12',remote]) as proc:
        time.sleep(2.2);frame=capture();assert frame and labels_match(frame,ref) and foreground()==GAME, 'Did not tap: title left the foreground'
        tap_time=time.monotonic();adb('shell','input','tap',*map(str,xy))
        for sec in (3,8):
            time.sleep(max(0,tap_time+sec-time.monotonic()));frame=capture();assert frame, 'Left game after PLAY; inconclusive'
            (out/f'after-play-{sec}s.png').write_bytes(frame)
        assert proc.wait(timeout=20)==0
    assert foreground()==GAME;adb('pull',remote,str(out/'play-menu.mp4'));adb('shell','rm',remote)
    assert 4000<(out/'play-menu.mp4').stat().st_size<4*1024**2
    sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
    record=dict(package=GAME,version='1.3.3',stockSha256=GAME_HASH,api=34,source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']),
       input='One tap inside verified visible PLAY label. No other game input.',tapXY=xy,screenSize=[w,h],labelOverlap=scores,
       secondsFromLaunch=round(tap_time-start,3),secondsFromRecorderCommand=round(tap_time-began,3),afterTapSamplesSeconds=[3,8],
       scope='User-visible stock game screens; no game internals, account, mod, manager or checker installed during recording.',
       sha256={p.name:sha(p) for p in sorted(out.iterdir())})
    (out/'observation.json').write_text(json.dumps(record,indent=2)+'\n');print(record)


if __name__=='__main__':
    try:run(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception:
        message=' | '.join(traceback.format_exc(limit=5).splitlines())[-2300:]
        print('::error title=Stock Play menu::'+message.replace('%','%25'),flush=True);raise
