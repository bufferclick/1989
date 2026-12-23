"""Does a fresh stock Mobile 1.3.3 install/launch create a player-facing folder?

Observe directory names on a disposable emulator. No manager, mod, writes to shared storage,
inspection of private app storage or attempt to place files beside an installed APK.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import traceback

from released_menu import GAME_HASH, foreground, ready_home, screenshot
from stock_info import LISTED_BYTES, MANAGER, inspect

GAME = 'com.OmegaMegaGigalIntel.GrannyLegacy'
SHARED = '/storage/emulated/0'


def adb(*args, timeout=40):
    r = subprocess.run(['adb', *args], capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError(f"adb {args[0]} returned {r.returncode}: {(r.stderr or r.stdout).strip()[-500:]}")
    return r.stdout.strip()


def public_directories():
    # No symlink traversal. Prune Android entirely, not just Android/data, and skip hidden entries.
    # Collect directory names, not file names or contents. The scope is the root + one level below it.
    # Expand only non-hidden public entries and never descend into a private/Android directory.
    listing = adb('shell', f'root="{SHARED}"; ' + r'''
        for parent in "$root"/*; do
            [ "${parent##*/}" != Android ] && [ ! -L "$parent" ] && [ -d "$parent" ] || continue
            printf '%s\n' "$parent"
            for child in "$parent"/*; do
                [ "${child##*/}" != Android ] && [ ! -L "$child" ] && [ -d "$child" ] || continue
                printf '%s\n' "$child"
            done
        done
        exit 0''')
    result = set()
    for path in listing.splitlines():
        assert path.startswith(SHARED + '/')
        relative = path[len(SHARED) + 1:]; parts = relative.split('/')
        assert 1 <= len(parts) <= 2 and all(part and part != 'Android' and not part.startswith('.') for part in parts)
        result.add(relative)
    assert result.intersection({'Download', 'Pictures', 'DCIM'}) and len(result) <= 128, 'Not a clean, mounted public volume'
    return result


def observe(apk, output):
    assert os.environ.get('RUNNER_ENVIRONMENT') == 'github-hosted', 'Fresh hosted test emulator only'
    assert adb('shell', 'getprop', 'ro.kernel.qemu') == '1' and adb('shell', 'getprop', 'ro.build.version.sdk') == '34'
    assert set(adb('shell', 'pm', 'list', 'packages').splitlines()).isdisjoint('package:'+p for p in (GAME, MANAGER, MANAGER+'.capturefixture'))
    tools = Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0'
    info = inspect(tools/'aapt', tools/'apksigner', apk)
    assert info['sha256'] == GAME_HASH and info['bytes'] == LISTED_BYTES
    assert (info['package'], info['versionName'], info['versionCode']) == (GAME, '1.3.3', 1)
    assert info['launcher'] == 'com.unity3d.player.UnityPlayerActivity'

    adb('shell','wm','size','720x1440'); adb('shell','wm','density','288')
    adb('shell','svc','power','stayon','true'); adb('shell','settings','put','system','screen_off_timeout','600000')
    adb('shell','input','keyevent','KEYCODE_WAKEUP'); adb('shell','wm','dismiss-keyguard')
    adb('shell','settings','put','secure','immersive_mode_confirmations','confirmed')  # OS first-use tip only
    ready_home()
    baseline = public_directories()
    assert 'Success' in adb('install', str(apk), timeout=180)
    samples = []
    def sample(phase, seconds=None):
        folders = public_directories()
        row = {'phase':phase, 'publicFoldersAddedSinceBaseline':sorted(folders - baseline),
               'publicFoldersRemovedSinceBaseline':sorted(baseline - folders)}
        if seconds is not None:
            row.update(foreground=foreground(), secondsAfterStart=seconds)
            print('::notice title=First-launch sample::'+json.dumps(row,separators=(',',':')), flush=True)
        samples.append(row)
    sample('installed, not opened')
    # Use the normal Home-screen MAIN/LAUNCHER intent, as in the successful stock direct-launch control.
    ready_home()
    start = time.monotonic()
    launch = adb('shell','am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER',
                 '-f','0x10200000','-n',GAME+'/'+info['launcher'],timeout=90)
    assert 'Status: ok' in launch, launch[-500:]
    for sec in (35, 108):
        time.sleep(max(0, start + sec - time.monotonic()))
        sample('first launch', round(time.monotonic()-start, 1))
    assert samples[-1]['foreground'] == GAME, f"No final foreground game; inconclusive. Observed: {[s.get('foreground') for s in samples[1:]]}"
    output.mkdir(parents=True, exist_ok=True)
    screenshot(output, 'foreground.png')
    assert foreground() == GAME
    record = {'package': GAME, 'version': info['versionName'], 'apkSha256': GAME_HASH, 'api':34,
              'scope':'Visible directory names in emulated shared storage, depth 1–2; Android and hidden directories excluded',
              'baseline': sorted(baseline), 'samples':samples}
    (output/'public-folders.json').write_text(json.dumps(record,indent=2)+'\n')
    print('::notice title=Public folder observation::'+json.dumps(record,separators=(',',':')).replace('%','%25'))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('apk',type=Path); cli.add_argument('out',type=Path)
    args=cli.parse_args()
    try:
        observe(args.apk,args.out)
    except Exception:
        reason = ' | '.join(traceback.format_exc(limit=4).splitlines())[-2800:]
        print('::error title=Public folder check::'+reason.replace('%','%25'), flush=True)
        raise
