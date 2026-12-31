"""Compare the first Stats Play with a full versus bounded loading window.

Use the original boot recorder, first-tap assertion and a fresh process on every
launch. Stop an arm at its FIRST failure. Neither arm can supply a release APK.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = '70f9f9dd6c2ad8d248ab64feddb94b54a54e6a6c'
MOUNT = 'Loading panel attached to game'
BOUNDS = re.compile(r'Bounded loading panel (\d+)x(\d+) in (\d+)x(\d+)')
STAGES = {MOUNT, 'Loading strip attached', 'Title listener running', 'Native title located',
          'Native title confirmed', 'Native Play branch active', 'Play branch signalled',
          'Play branch ready', 'Fail open without Play signal'}


def prepare(arm):
    # This script is never called by the player, its build, or either publisher.
    path = ROOT/'performance-lab/android/src/app/buffer/n1989/game/LoadingPanel.java'
    code = path.read_text()
    anchor = '        WindowManager.LayoutParams p=new WindowManager.LayoutParams(-1,-1,'
    end = '            windows.addView(page,p);added=true;'
    assert code.count(anchor) == code.count(end) == 1 and 'Bounded loading panel' not in code
    if arm == 'bounded':
        # Same page, flags, focus, surface route and scene challenges. Change the
        # actual Window geometry, not just a child's background alpha. The game
        # always has a visible margin; the center still covers the stock wordmark.
        path.write_text(code.replace(anchor, '''        if(root.getWidth()<2 || root.getHeight()<2){root.postOnAnimation(mount);return;}
        WindowManager.LayoutParams p=new WindowManager.LayoutParams(root.getWidth()*3/4,root.getHeight()/2,''').replace(end, '''            p.gravity=android.view.Gravity.CENTER;
'''+end+'''
            page.post(()->Log.d("RotoStartup","Bounded loading panel "+page.getWidth()+"x"+page.getHeight()+" in "+root.getWidth()+"x"+root.getHeight()));'''))


def observe(arm):
    sys.path[:0] = [str(ROOT/name) for name in ('local-game','checks','spawn-build')]
    import check_boot as boot
    from loading_caption import caption
    from observe_render_wait import Trace
    r = boot.r
    from title_observation import first_dispatch
    assert r.M == 'app.buffer.n1989.player.rehearsal' and r.EDITION == '26.22'
    assert r.shell('getprop','ro.kernel.qemu') == '1' and r.identity(r.MANAGER)['package'] == r.M
    with zipfile.ZipFile(r.MANAGER) as player:
        host = player.read('assets/frame-meter.bin')
    assert (b'Bounded loading panel' in host) == (arm == 'bounded') and MOUNT.encode() in host
    if arm == 'full': assert len(host) == 95280  # exact built-in host size at the failed request
    report = dict(arm=arm, source=BASE, observer=os.environ['GITHUB_SHA'], run=int(os.environ['GITHUB_RUN_ID']),
                  host=hashlib.sha256(host).hexdigest(), takes=[])
    out = r.OUT/'window-trial.json'
    def save():out.write_text(json.dumps(report,indent=2)+'\n')
    save()
    r.install_stock(r.APK)
    for mode in ('wifi','data'):r.shell('svc',mode,'disable')
    # Same preparation as the release-blocking capture, including the stock
    # control and inspecting the installed game before force-stopping it.
    try:stock, stock_time = boot.capture(r.GAME,r.LAUNCH,'stock')
    except r.base.ReturnedHome:
        # Only the *stock* launcher has the already established exit control.
        stock, stock_time = boot.capture(r.GAME,r.LAUNCH,'stock-after-launcher');stock_time['priorLauncherExit']=True
    report['stockTitle'] = stock_time;save()
    r.shell('am','force-stop',r.GAME)
    assert 'Success' in r.adb('install',r.MANAGER);r.home()
    mod = r.OUT/'Performance-Stats.roto';r.ui.push(mod,mod.name);r.add(mod.name)
    r.ui.tap(r.tap_sign(1,'Install'));r.opened_game(r.COPY)
    game = r.installed_copy(r.COPY);package = r.identity(game);assert package['package'] == r.COPY
    flags = boot.playlist(game);assert flags[:2]==(True,True) and len(flags[2])==1 and flags[2][0][0]=='' and abs(flags[2][0][1]-.04)<1e-6 and boot.android_flag(game)
    report['game'] = package['sha256'];prior = r.shell('pidof',r.COPY);seen = {prior}
    for take in range(1,5):
        label = f'stats-{take}';trace = Trace();trace.start(r.COPY)
        row = dict(take=take, previousPid=prior, firstPlay=False);report['takes'].append(row)
        try:
            images, timing = boot.capture(r.COPY,r.STATS_ACTIVITY,label,tap_on_ready=True)
            # capture() already saw Options in response to the first system tap,
            # the focused scene reply, and a following output buffer in THAT PID.
            row.update(firstPlay=True, observation=timing)
            row['wordmark'] = boot.unity_comparison(stock,images)
            row['loading'] = caption(r.OUT/f'boot-{label}.mp4', r.OUT/f'loading-{label}.png')
        finally:
            try:
                pid = r.shell('pidof',r.COPY);assert re.fullmatch(r'[1-9]\d*',pid) and pid not in seen
                assert r.base.foreground()==r.COPY
                if row['firstPlay']:assert row['observation']['statsFirstPlay']['pid']==int(pid)
                row['pid'] = int(pid);seen.add(pid);prior=pid
                lines = r.adb('logcat','--pid',pid,'-d','-v','raw','RotoStartup:D','*:S').splitlines()
                row['sceneEvents'] = [s for s in lines if s in STAGES][-16:]
                row['firstDispatch'] = first_dispatch(r,pid)
                row['geometry'] = [list(map(int,m.groups())) for s in lines if (m:=BOUNDS.fullmatch(s))]
                row['renderTrace'] = trace.describe(r.COPY,pid)
                if arm=='bounded' and row['firstPlay']:
                    assert any(w>0 and h>0 and w==rw*3//4 and h==rh//2 for w,h,rw,rh in row['geometry']), row['geometry']
            finally:
                trace.close();save()
                print('::notice title=Recorded cold Stats trial::'+json.dumps(row,separators=(',',':')),flush=True)
    assert r.identity(r.installed_copy(r.COPY))==package


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['prepare','observe']);p.add_argument('arm',choices=['full','bounded']);a=p.parse_args()
    assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted' and os.environ['BOOT_WINDOW_TRIAL']=='disposable' and not os.environ.get('PLAYER_SIGNING')
    (prepare if a.mode=='prepare' else observe)(a.arm)
