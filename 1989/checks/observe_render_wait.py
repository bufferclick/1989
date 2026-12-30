"""Trace the unchanged panel candidate around ordinary cold launches on a disposable AVD.

Only the final allowlisted summary leaves the runner. No debugging privileges,
code in the game, APK upload, rescue gesture or change to a release matcher.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'optimization-lab'))
from benchmark import run as benchmark, r, P
from render_wait_trace import summarize
from title_threads import threads

SOURCE='6dc38aa398ec407c31c97444fcb249910894baac'


class Trace:
    def __init__(self):self.raw=self.proc=None;self.package=None

    def start(self,pkg):
        self.close();self.raw=tempfile.TemporaryFile();self.package=pkg
        # Kernel scheduling and Android framework graphics sections. A short
        # fixed window ends before the loading screen's fail-open timeout so a
        # 135-second Options search can't overwrite the first rendered frame.
        self.proc=subprocess.Popen(['adb','shell','atrace','-b','8192','-t','24','gfx','view','sched'],stdout=self.raw,stderr=subprocess.DEVNULL)

    def close(self):
        if self.proc is not None:
            try:self.proc.wait(timeout=32)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
            self.proc=None
        if self.raw is not None:self.raw.close();self.raw=None
        self.package=None

    def describe(self,pkg,pid):
        assert self.package==pkg and re.fullmatch(r'[1-9]\d*',pid) and r.base.foreground()==pkg and r.shell('pidof',pkg)==pid
        ps=threads(r.shell('ps','-AT','-o','PID,TID,STAT,TIME+,WCHAN,CMD'),pid);roles={k:v['role'] for k,v in ps.items()};row=dict(pid=int(pid))
        try:
            code=self.proc.wait(timeout=32);size=self.raw.seek(0,2);self.raw.seek(0)
            if code or not 0<size<192<<20:raise ValueError('No bounded trace')
            row.update(summarize(self.raw,roles,pid),traceObserved=True)
        except (subprocess.TimeoutExpired,ValueError):row['traceObserved']=False
        finally:self.close()
        assert r.shell('pidof',pkg)==pid
        return row


def stock(trace):
    r.base.start(r.GAME,r.LAUNCH);pid=r.shell('pidof',r.GAME)
    r.base.get_frame(r.GAME,'native-stock-title.png',r.base.REFS/'before-play.png',r.base.TITLE,detect_home=True)
    r.intro_tools().tap(r.GAME,340,390)
    r.base.get_frame(r.GAME,'native-stock-options.png',r.base.REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)))
    return dict(matchedOptions=True,**trace.describe(r.GAME,pid))


def run():
    assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted' and r.M=='app.buffer.n1989.player.rehearsal' and r.EDITION=='26.22'
    assert r.shell('getprop','ro.kernel.qemu')=='1'
    with zipfile.ZipFile(r.MANAGER) as apk:
        host=apk.read('assets/frame-meter.bin');assert len(host)==94756 and b'Loading panel attached to game' in host and not any(s in host for s in (b'RotoTestWait',b'RotoTestPanel',b'RotoTestOptions'))
    report=dict(playerBase=SOURCE,observer=os.environ['GITHUB_SHA'],host=hashlib.sha256(host).hexdigest());trace=Trace();ordinary=r.base.start
    def start(pkg,activity):
        if pkg in (P,r.GAME):trace.start(pkg)
        ordinary(pkg,activity)
    r.base.start=start
    try:
        try:benchmark(rehearsal=True)
        except RuntimeError as err:
            m=re.fullmatch(r'No matched in-game screen: (A1|B1|B2|A2)-options\.png; foreground '+re.escape(P),str(err))
            if not m:raise
            stage=m[1]+'-cold-play';e=json.loads((r.OUT/(stage+'-startup.json')).read_bytes());assert e['stage']==stage and e['package']==P and e['foreground']==P and e['titleMatchedBeforeTap'] is True
            report['stopped']=dict(stage=stage,signals=e['loadingSignals'],surface=e['surfaceFrames'],**trace.describe(P,e['pid']))
            report['stock']=stock(trace);raise
        report['coldTakesCompleted']=True;report['stock']=stock(trace)
    finally:
        trace.close();r.base.start=ordinary
        (r.OUT/'render-diagnostic.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':run()
