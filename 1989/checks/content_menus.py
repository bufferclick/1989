"""Look for a player-facing content importer in four stock menu branches, on a clean AVD.
Only the named entry buttons are tapped. Do not sign in, buy items or follow any external app.
"""
import io
import json
import os
from pathlib import Path
import sys
import time
import traceback

from PIL import Image
from play_menu import GAME, GAME_HASH, SIZE, adb, capture, foreground, labels_match, ready_home
from stock_info import LISTED_BYTES, inspect, sha256

REFS = Path(__file__).parent / 'results/mobile-1.3.3/play-menu'
TITLE = 'before-play.png'
OPTIONS = 'after-play-8s.png'
PINS = {TITLE: 'aaf4167d1d7f0f2820c1b1088a733a9e8788ebe64ad78d38d095bee70cf5f6f9',
        OPTIONS: 'e957bde961173e565983b0c76c483e02cb01f13a4ef29be95decce104b74ea03'}
# (reference, two lettering regions, point relative to the reviewed 1440 x 720 frame)
BUTTONS = {
    'shop': (TITLE, ((196,42,354,88), (258,348,426,432)), (278,64)),
    'achievements': (TITLE, ((430,42,675,88), (268,552,389,604)), (553,64)),
    'play': (TITLE, ((258,348,426,432), (268,552,389,604)), (340,390)),
    'help': (OPTIONS, ((393,65,562,131), (626,25,827,67)), (476,81)),
    'continue': (OPTIONS, ((1170,628,1393,687), (626,25,827,67)), (1280,657)),
}


def tap_button(key, out, prefix):
    refname, boxes, (x,y) = BUTTONS[key]; refpath = REFS/refname
    assert sha256(refpath) == PINS[refname]
    with Image.open(refpath) as image:
        ref = image.convert('L')
    assert ref.size == SIZE
    until = time.monotonic() + 125
    while time.monotonic() < until:
        frame = capture()
        score = labels_match(frame, ref, boxes) if frame else None
        if score:
            w,h = Image.open(io.BytesIO(frame)).size
            point = [round(x*w/SIZE[0]), round(y*h/SIZE[1])]
            assert foreground() == GAME
            adb('shell','input','tap',*map(str,point))
            (out/(prefix+'-before.png')).write_bytes(frame)
            return {'button':key, 'tapXY':point, 'overlap':score}
        time.sleep(2)
    raise RuntimeError(f'{key}: reviewed button not matched; tap withheld')


def run(apk, out):
    assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted' and adb('shell','getprop','ro.kernel.qemu')=='1'
    assert adb('shell','getprop','ro.build.version.sdk')=='34'
    assert not adb('shell','pm','list','packages',GAME) and not adb('shell','pm','list','packages','app.buffer.n1989')
    t=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0'
    game=inspect(t/'aapt', t/'apksigner', apk)
    assert (game['package'],game['versionName'],game['versionCode'],game['bytes'],game['sha256']) == (GAME,'1.3.3',1,LISTED_BYTES,GAME_HASH)
    assert game['launcher']=='com.unity3d.player.UnityPlayerActivity' and game['signerSha256']==['d3c47cabef7a88f5f80298d37e3579acc91aeb7b96755263cc21602e70d12211']
    out.mkdir(parents=True,exist_ok=False)
    result={'game':game,'api':34,'source':os.environ['GITHUB_SHA'],'run':int(os.environ['GITHUB_RUN_ID']),'branches':{}}
    adb('shell','wm','size','720x1440'); adb('shell','wm','density','288')
    adb('shell','settings','put','secure','immersive_mode_confirmations','confirmed')
    adb('shell','svc','power','stayon','true'); adb('shell','settings','put','system','screen_off_timeout','600000')
    adb('shell','input','keyevent','KEYCODE_WAKEUP'); adb('shell','wm','dismiss-keyguard');ready_home()
    assert 'Success' in adb('install',str(apk),timeout=180);ready_home()
    for branch in ('shop','achievements','help','continue'):
        adb('shell','am','force-stop',GAME)
        assert 'Status: ok' in adb('shell','am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000','-n',GAME+'/'+game['launcher'],timeout=90)
        taps=[]
        if branch in ('help','continue'):
            taps.append(tap_button('play',out,branch+'-play'))
        taps.append(tap_button(branch,out,branch))
        last_tap=time.monotonic();samples=[]
        for offset in (4,12):
            time.sleep(max(0,last_tap+offset-time.monotonic()));frame=capture()
            row={'seconds':round(time.monotonic()-last_tap,2),'foreground':foreground()}
            if frame and row['foreground']==GAME:
                name=f'{branch}-{offset}s.png';(out/name).write_bytes(frame);row['frame']=name
            samples.append(row)
        result['branches'][branch]={'taps':taps,'samples':samples}
        print(branch,samples,flush=True)
    result['sha256']={p.name:sha256(p) for p in sorted(out.glob('*.png'))}
    (out/'menus.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    try: run(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception:
        print('::error title=Stock content menus::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-2300:].replace('%','%25'),flush=True);raise
