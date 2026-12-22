"""Observe launch/current/download/Android-confirmation/update/current on a disposable Android 14 AVD.

Only the separate CI-debug-signed .updatecheck package has the local source. The transport is real
HTTP via adb reverse; refs, releases, and the higher-version APK come from this runner, not GitHub.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import hashlib
import json
import os
import re
import threading
import time

import preview as ui

APP = 'app.buffer.n1989.updatecheck'
INSTALLERS = {'com.google.android.packageinstaller', 'com.android.packageinstaller', 'com.android.permissioncontroller', 'com.google.android.permissioncontroller'}
OUT = Path('deliver/update-check'); INPUT = Path(os.environ['RUNNER_TEMP'])/'manager-rehearsal'

def wait_node(test, seconds=35):
    limit=time.monotonic()+seconds; nodes=[]
    while time.monotonic()<limit:
        nodes=ui.tree(); found=next((n for n in nodes if test(n)),None)
        if found is not None:return found
    raise RuntimeError('Expected Android UI not reached: '+str(ui.labels(nodes))[:1300])

def has(n, package, label):
    return n.get('package')==package and label in [n.get('text'), n.get('content-desc')]

def see(label):return wait_node(lambda n:has(n,APP,label))
def touch(label):ui.touch(see(label))
def start():
    result=ui.adb('shell','am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000','-n',APP+'/app.buffer.n1989.Desk').decode()
    assert 'Status: ok' in result, result

def launcher(n):return 'launcher' in n.get('package','').lower()

def crash_report():
    # Only the test package's crash on this disposable emulator, never other apps' logs.
    lines=ui.adb('logcat','-b','crash','-d','-t','100','-v','brief').decode(errors='replace').splitlines()
    for i,line in enumerate(lines):
        if 'Process: '+APP+',' in line:return ' | '.join(lines[i:i+12])[:1600]
    return ''
def reopen():
    # Wait until Android has actually foregrounded Home before bringing back the warm task.
    # Sending HOME and MAIN back-to-back can leave the original activity continuously visible.
    ui.adb('shell','am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.HOME')
    wait_node(launcher)
    start()
def shot(name):
    b=ui.adb('exec-out','screencap','-p');assert b.startswith(b'\x89PNG\r\n\x1a\n');(OUT/name).write_bytes(b)

def run():
    assert ui.adb('shell','getprop','ro.kernel.qemu').strip()==b'1'
    assert 'package:'+APP not in ui.adb('shell','pm','list','packages').decode().splitlines()
    old=(INPUT/'old-edition').read_text().strip(); new=Path('1989/android/version.txt').read_text().strip()
    apks={v:(INPUT/f'1989.{v}.apk').read_bytes() for v in (old,new)}
    downloads={f'/1989.{v}.apk':data for v,data in apks.items()}
    state={'latest':old, 'gets':0, 'refs':0}; lock=threading.Lock(); records={}
    hold_next=threading.Event(); held=threading.Event(); release=threading.Event()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):pass
        def do_GET(self):
            pause=False
            with lock:
                if self.path=='/refs':
                    state['refs']+=1; v=state['latest']
                    body=json.dumps([{'ref':'refs/tags/v'+v},{'ref':'refs/tags/v1.3.3'}]).encode()
                    if hold_next.is_set():hold_next.clear();pause=True;held.set()
                elif self.path.startswith('/releases/v') and self.path[len('/releases/v'):] in apks:
                    v=self.path[len('/releases/v'):];name=f'1989.{v}.apk';data=apks[v]
                    body=json.dumps({'tag_name':'v'+v,'draft':False,'prerelease':False,'assets':[{'name':name,'state':'uploaded','size':len(data),'digest':'sha256:'+hashlib.sha256(data).hexdigest(),'browser_download_url':f'https://github.com/bufferclick/1989/releases/download/v{v}/{name}'}]}).encode()
                elif self.path in downloads:state['gets']+=1;body=downloads[self.path]
                else:self.send_error(404);return
            if pause and not release.wait(30):self.send_error(504);return
            self.send_response(200);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    server=ThreadingHTTPServer(('127.0.0.1',18789),Handler); threading.Thread(target=server.serve_forever,daemon=True).start()
    OUT.mkdir(exist_ok=True,parents=True); ui.adb('reverse','tcp:18789','tcp:18789')
    try:
        ui.adb('install',str(INPUT/f'1989.{old}.apk'));start();see('Up to date · v'+old);assert state['gets']==0
        # Persist a real piece of user data in the old test installation. Do not use run-as or edit app files.
        touch('Setup tab');touch('Confirm game');touch(ui.FIXTURE);touch('Pair');see('Paired · ROTO API 1')
        ui.import_sample('legacy-granny.roto','Legacy: Granny',APP)
        enabled='Buffer · v1.0 · Enabled';see(enabled);see('Up to date · v'+old)
        shot('01-current.png');records['initial']={'version':old,'apkGETs':state['gets'],'enabledMod':'buffer.legacy-granny'}
        # Freeze one real in-flight check on an older index. A second return must queue a fresh check.
        hold_next.set();reopen();assert held.wait(8), 'No release check on warm entry'
        with lock:state['latest']=new
        reopen();release.set();banner='Install verified update · v'+new;see(banner);see(f'Verified v{new} is ready to install.')
        assert state['gets']==1;shot('02-downloaded.png');records['newerOnEntry']={'version':new,'apkGETs':state['gets'],'bytes':len(apks[new]),'sha256':hashlib.sha256(apks[new]).hexdigest()}
        before=state['refs']; reopen();limit=time.monotonic()+12
        while state['refs']==before and time.monotonic()<limit:time.sleep(.15)
        assert state['refs']>before;see(banner);assert state['gets']==1
        touch(banner)
        # Use Android's visible consent screens. Never suppress verification or confirm a security warning.
        target=lambda n:n.get('package') in INSTALLERS and n.get('text','').lower()=='update' and n.get('enabled')=='true'
        consent=wait_node(lambda n:target(n) or has(n,'com.android.settings','Allow from this source'))
        if consent.get('package')=='com.android.settings':
            ui.touch(consent);ui.adb('shell','input','keyevent','KEYCODE_BACK');touch(banner)
        update=wait_node(target);shot('03-android-confirmation.png');ui.touch(update)
        year,seq=map(int,new.split('.'));code=year*1000+seq;end=time.monotonic()+50
        while time.monotonic()<end:
            if re.search(rf'\bversionCode={code}\b',ui.adb('shell','dumpsys','package',APP).decode()):break
            time.sleep(.5)
        else:raise RuntimeError('OS did not install the consented same-key update')
        # versionCode can change before the installer's completion activity becomes visible. Open from
        # its real success screen instead of racing a launcher intent against that last OS transition.
        wait_node(lambda n:n.get('package') in INSTALLERS and n.get('text','').lower()=='app installed.')
        open_button=wait_node(lambda n:n.get('package') in INSTALLERS and n.get('text','').lower()=='open' and n.get('enabled')=='true')
        shot('03b-android-installed.png');ui.touch(open_button)
        # A self-update kills the initiating task. Some Android 14 installers dismiss to Home even
        # after Open. Enter through the normal launcher in that case; do not reinstall or edit state.
        landing=wait_node(lambda n:n.get('package')==APP or launcher(n))
        route='Android installer Open'
        if launcher(landing):
            crash=crash_report();assert not crash,crash
            route='Home launcher after installer closed';start()
        see('Up to date · v'+new);see('Paired · ROTO API 1');see('Legacy: Granny');see(enabled);assert state['gets']==1
        crash=crash_report();assert not crash,crash
        assert not any(has(n,APP,banner) for n in ui.tree());shot('04-current-after-upgrade.png')
        records['installed']={'package':APP,'version':new,'versionCode':code,'apkGETs':state['gets'],'pairingPreserved':True,'enabledModPreserved':'buffer.legacy-granny','inFlightReentryRechecked':True,'installerConfirmation':True,'reopenedFrom':route}
        (OUT/'rehearsal.json').write_text(json.dumps(records,indent=2)+'\n');print('::notice title=On-entry update rehearsal::'+json.dumps(records,separators=(',',':')))
    except Exception:
        crash=crash_report();diagnosis=crash or 'no test-manager crash in Android crash buffer'
        print('::error title=Update rehearsal diagnostic::'+f'{state}; {diagnosis}'.replace('%','%25').replace('\n',' '),flush=True);raise
    finally:
        release.set();ui.adb('reverse','--remove','tcp:18789');server.shutdown();server.server_close()

if __name__=='__main__':
    try:run()
    except Exception as e:
        print('::error title=On-entry update rehearsal::'+str(e).replace('%','%25').replace('\n',' ')[:2200]);raise
