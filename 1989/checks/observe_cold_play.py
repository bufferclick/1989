"""Read-only diagnosis of the twelfth candidate's stopped optimized cold Play.

Run the unmodified non-shipping benchmark. Only AFTER its ordinary first tap
has failed and the named stop is saved, inspect that still-foreground process.
Then compare an independent first Play in the installed, unmodified stock game.
No second tap on a missed title, flags, root, injected code, or player release.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import zipfile

WAIT=os.environ.get('TITLE_WAIT_COVERAGE')=='disposable-fixture'
PANEL=os.environ.get('TITLE_COVERAGE_LAYER')=='panel'

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'optimization-lab'))
from benchmark import run as benchmark, r, P
from title_threads import snapshot

SOURCE='80779eafd21e2c6a38eb12ec6f1d38c2643de449'


def save(name, row):
    assert name in ('input','stopped','stock')
    (r.OUT/('thread-summary-'+name+'.json')).write_text(json.dumps(row,indent=2)+'\n')


def panel_observation(pid):
    assert re.fullmatch(r'[1-9]\d*',pid)
    lines=r.adb('logcat','--pid',pid,'-d','-v','raw','-s','RotoTestPanel:D','*:S').splitlines()
    return [s for s in lines if re.fullmatch(r'unavailable|mounted \d{1,5}x\d{1,5} parent=\d{1,5}x\d{1,5} focused=(?:true|false)',s)][-2:]


def observe_stock():
    assert r.GAME!=P
    r.base.start(r.GAME,r.LAUNCH)
    r.base.get_frame(r.GAME,'diagnostic-stock-title.png',r.base.REFS/'before-play.png',r.base.TITLE,detect_home=True)
    pid=r.shell('pidof',r.GAME)
    r.intro_tools().tap(r.GAME,340,390)
    try:
        r.base.get_frame(r.GAME,'diagnostic-stock-options.png',r.base.REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)))
    except RuntimeError:
        save('stock',dict(matchedOptions=False,**snapshot(r,r.GAME,pid)))
        raise
    save('stock',dict(matchedOptions=True,**snapshot(r,r.GAME,pid)))


def run():
    assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted' and r.M=='app.buffer.n1989.player.rehearsal' and r.EDITION=='26.22'
    with zipfile.ZipFile(r.MANAGER) as apk:
        host=apk.read('assets/frame-meter.bin');assert b'RotoTestOptions' not in host
        assert (b'RotoTestPanel' in host)==PANEL
        if WAIT: assert b'RotoTestWait' in host and 93196<len(host)<=98304
        else: assert b'RotoTestWait' not in host and len(host)==93196
    save('input',dict(playerBase=SOURCE,disposableWaitObserver=WAIT,loadingLayer='panel' if PANEL else 'sibling',observer=os.environ['GITHUB_SHA'],host=hashlib.sha256(host).hexdigest()))
    try:
        benchmark(rehearsal=True)
    except RuntimeError as error:
        # Don't inspect the installer, a document, an unrelated failure, or an
        # already-replaced process. Keep the benchmark failure even if the
        # independent stock control opens Options on its first tap.
        match=re.fullmatch(r'No matched in-game screen: (A1|B1|B2|A2)(-installer)?-options\.png; foreground '+re.escape(P),str(error))
        if not match: raise
        stage=match[1]+('-installer-play' if match[2] else '-cold-play');obs=json.loads((r.OUT/(stage+'-startup.json')).read_bytes())
        assert obs['stage']==stage and obs['package']==P and obs['foreground']==P and obs['titleMatchedBeforeTap'] is True
        result=snapshot(r,P,obs['pid'])
        if WAIT:
            cat=r.adb('logcat','--pid',obs['pid'],'-d','-v','raw','-s','RotoTestWait:I','*:S')
            row=r'(?:1|2) (?:RUNNABLE|BLOCKED|WAITING|TIMED_WAITING|TERMINATED|NEW) [a-zA-Z]+(?:/[a-zA-Z]+){0,30}'
            result['managedWait']=[line.strip() for line in cat.splitlines() if re.fullmatch(row,line.strip())][:2]
        if PANEL:result['panel']=panel_observation(obs['pid'])
        save('stopped',dict(stage=stage,loading=obs['loadingSignals'],dispatch=obs['firstDispatch'],**result))
        observe_stock()
        raise
    print('::notice title=No stopped Play to inspect::All four takes completed on the diagnostic AVD. This is not release evidence.',flush=True)
    observe_stock()


if __name__=='__main__':run()
