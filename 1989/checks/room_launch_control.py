"""Read-only comparison of the public 26.15 and held 26.16 player on separate clean AVDs.
Not a release selection: partial, dark and black frames must remain negative observations.
"""
from pathlib import Path
import hashlib, io, json, os, re, subprocess, sys, time, zipfile
from PIL import Image, ImageStat
ROOT=Path(__file__).resolve().parents[1]; TMP=Path(os.environ['RUNNER_TEMP']); ED=os.environ['CONTROL_PLAYER']
HOLD=json.loads((ROOT/'checks/results/mod-studio/v26.16/held-request.json').read_bytes()); OLD=HOLD['publicBaseline']; NEW=HOLD['manager']; PKG='app.buffer.n1989.player'
assert ED in {OLD['version'],NEW['versionName']} and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
asset='Granny-Spawn-Selector.roto'; studio=TMP/'studio'; out=studio/'out';sha=lambda b:hashlib.sha256(b).hexdigest()

def prepare():
    def api(path):return subprocess.check_output(['gh','api','repos/bufferclick/1989/'+path])
    out.mkdir(parents=True); apk=out/'1989.apk'
    if ED==OLD['version']:
        subprocess.run(['gh','release','download','1989-player-v'+ED,'-R','bufferclick/1989','-p','1989.apk','-D',out],check=True);ref=OLD
    else:
        run=HOLD['playerRun'];route='actions/runs/'+str(run);r=json.loads(api(route));assert r['head_sha']==HOLD['testedSource'] and r['path']=='.github/workflows/1989-mod-studio.yml' and r['head_branch']=='arena/8537d727-captest';jobs=json.loads(api(route+'/jobs'))['jobs'];assert any(j['name']=='build' and j['conclusion']=='success' and j['id']==HOLD['jobs']['build']['id'] for j in jobs)
        ref=NEW;art=HOLD['candidateArtifact'];a,=[a for a in json.loads(api(route+'/artifacts'))['artifacts'] if a['id']==art['id']];assert not a['expired'] and a['name']=='mod-studio-output' and all(a[k]==v for k,v in art.items()) and a['size_in_bytes']<64<<20
        b=api(f"actions/artifacts/{a['id']}/zip");assert len(b)==a['size_in_bytes'] and 'sha256:'+sha(b)==a['digest']
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            assert z.namelist().count('1989.apk')==1 and z.getinfo('1989.apk').file_size==NEW['bytes'] and json.loads(z.read('record.json'))['manager']==NEW
            apk.write_bytes(z.read('1989.apk'))
    assert apk.stat().st_size==ref['bytes'] and sha(apk.read_bytes())==ref['sha256'];(studio/'manager-package').write_text(PKG+'\n');assert (TMP/asset).read_bytes()==(ROOT/'mods'/asset).read_bytes()

def observe():
    sys.path.insert(0,str(ROOT/'spawn-build'));import import_test as t
    r=t.r;pkg=r.COPY;identity=r.identity(r.MANAGER);assert (identity['versionName'],identity['package'],identity['sha256'],identity['signerSha256'])==(ED,PKG,(OLD if ED==OLD['version'] else NEW)['sha256'],[OLD['signerSha256']]);r.EDITION=ED  # UI expectation only
    r.install_stock(r.APK)
    for mode in ('wifi','data'):r.shell('svc',mode,'disable')
    assert 'Success' in r.adb('install',r.MANAGER);r.home();r.own('0 mods loaded');r.ui.push(TMP/asset,asset);r.add(asset);r.own(t.row+', In use');r.ui.tap(r.tap_sign(1,'Install'));r.opened_game(pkg)
    ref=Image.open(r.base.REFS/'before-play.png').convert('L');results={}
    def title(stage):
        ts=time.monotonic();end=ts+95;last=None;matched=False;changes=0;prior=None
        while time.monotonic()<end:
            raw=r.base.snap(pkg)
            if raw:
                last=raw;h=sha(raw);changes+=int(prior is not None and h!=prior);prior=h
                if Image.open(io.BytesIO(raw)).size==(1440,720) and r.base.labels_match(raw,ref,r.base.TITLE):matched=True;break
            time.sleep(1.2)
        window=r.shell('dumpsys','window','windows');power=r.shell('dumpsys','power');pid=r.shell('pidof',pkg);focus=[s for s in window.splitlines() if 'mCurrentFocus=' in s];avg=[round(v,1) for v in ImageStat.Stat(Image.open(io.BytesIO(last)).convert('RGB')).mean] if last else None
        results[stage]=dict(visibleTitle=matched,foreground=r.base.foreground(),seconds=round(time.monotonic()-ts,1),pid=pid,screenSha256=sha(last) if last else None,averageRGB=avg,frameChanges=changes,awake='mWakefulness=Awake' in power,windowFocus=any(pkg in s for s in focus) if focus else None)
        if last:(out/(stage+'.png')).write_bytes(last)
        print('::notice title=Control '+stage+'::'+json.dumps(results[stage]),flush=True)
    def leave():
        if r.base.foreground()==pkg:t.android_home()
        else:assert r.base.foreground() in ('com.google.android.apps.nexuslauncher','com.android.launcher3'), 'Unexpected intervening application'
    title('installer');installed=t.read_installed(True,builtins=False)
    leave();assert 'Status: ok' in r.adb('shell','am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000','-n',pkg+'/'+r.STATS_ACTIVITY,timeout=100);title('return')
    leave();r.base.start(pkg,r.STATS_ACTIVITY);title('cold');options=False
    if results['cold']['visibleTitle']:
        t.options(r.intro_tools(),'control',True);options=True
    report=dict(player=identity,pack=sha((TMP/asset).read_bytes()),installed=installed,stages=results,optionsOnCold=options,scope='Public predecessor or exact held candidate; same clean Android configuration, stock game and separate pack. Each visible title uses the unchanged stock lettering test. Not a four-room playthrough or a publication test.')
    print('::notice title=Matched Android startup comparison::'+json.dumps(report),flush=True)
    (out/'startup.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':{'prepare':prepare,'observe':observe}[sys.argv[1]]()
