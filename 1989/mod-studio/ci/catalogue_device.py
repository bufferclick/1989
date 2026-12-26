"""Private library only: upgrade a pre-retirement installation and exercise real Android UI.
No game, stock APK, publishing credential, external website or permanent signer is required.
"""
import hashlib,json,os,sys,threading,traceback
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'1989/apk-check/ci'))
import device as ui
D=Path(os.environ['RUNNER_TEMP'])/'catalogue-test';PKG=ui.PKG='app.buffer.n1989.player.rehearsal'
ACTIVITY='app.buffer.n1989.studio.ModStudio';STACK=ROOT/'1989/mods';OLD=ROOT/'1989/mod-studio/ci/fixtures/public-26.17/No-Start-Credits.roto'
FILES=ROOT/'1989roto/web/src/mod-releases.json'

def check():
    spec=json.loads(FILES.read_bytes());cards=json.loads((D/'cards.json').read_bytes());assert {m['id'] for m in cards}=={r['id'] for r in spec}
    urls={r['id']:'/packs/'+r['sha256']+'/'+r['file'].rsplit('/',1)[1] for r in spec};assets={urls[r['id']]:(STACK/r['file'].rsplit('/',1)[1]).read_bytes() for r in spec}
    assert all(len(assets[urls[r['id']]])==r['bytes'] and hashlib.sha256(assets[urls[r['id']]]).hexdigest()==r['sha256'] for r in spec)
    key='buffer.better-controls';credit='buffer.no-start-credits';state=dict(damage=False,oldSite=False);gets=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            if self.path=='/catalogue.json':
                visible=[m|{'version':'1.0'} if state['oldSite'] and m['id']==credit else m for m in cards]
                data=json.dumps(dict(schema=1,mods=visible,updates=[],playerUpdates=spec,siteFiles=urls)).encode()
            elif self.path in assets:
                data=assets[self.path];gets.append(self.path)
                if state['damage'] and self.path==urls[key]:data=data[:-1]+bytes([data[-1]^1])
            elif self.path=='/refs':data=b'[]'
            elif self.path=='/catalog.json':data=b'null'
            else:self.send_error(404);return
            self.send_response(200);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    server=ThreadingHTTPServer(('127.0.0.1',18789),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
    def node(text):return ui.wait(lambda n:n.get('package')==PKG and text in [n.get('text'),n.get('content-desc')])
    def tap(text):ui.tap(node(text))
    def start():ui.shell('am','force-stop',PKG);assert b'Status: ok' in ui.shell('am','start','-W','-n',PKG+'/'+ACTIVITY)
    def imported(path,name):ui.push(path,name);tap('Add mod');tap('Choose .roto files');ui.file_row(name)
    def check_order(rows):
        # This fixture uses a tall portrait display: all three library row descriptions should be observable together.
        labels=[n.get('content-desc','') for n in ui.tree() if n.get('package')==PKG];assert [v for v in labels if v in rows]==rows,labels
    def downloads():return ui.shell('ls','-1','/sdcard/Download').decode().splitlines()
    def shot(name):(D/name).write_bytes(ui.adb('exec-out','screencap','-p'))
    legacy='Legacy: Granny, By Buffer, In use';credits='No Start Credits, By bufferclick, Off';retired='Pocket Menu, By bufferclick, In use';better='Better Controls, By bufferclick, In use'
    ui.adb('reverse','tcp:18789','tcp:18789')
    try:
        ui.shell('wm','size','720x1440');ui.shell('wm','density','225');ui.shell('wm','dismiss-keyguard');ui.shell('mkdir','-p','/sdcard/Download')
        assert b'Success' in ui.adb('install',D/'previous.apk');start();node('26.13');imported(STACK/'Legacy-Granny.roto','Legacy-Granny.roto');node(legacy)
        imported(D/'old-family.roto','Before-upgrade.roto');node(retired);imported(OLD,'Prior-Credits.roto');tap('No Start Credits, By bufferclick, In use');tap('Turn off');node(credits);check_order([credits,retired,legacy])
        assert b'Success' in ui.adb('install','-r',D/'current.apk');start();node('1 mod can be updated');check_order([credits+', update available',legacy]);node('2 mods loaded')
        assert all('Pocket Menu' not in ui.label(n) for n in ui.tree())
        # Replacement is private and in place, with an off switch. Now the same old file is refused.
        tap('1 mod can be updated');node('1 mod updated');check_order([credits,legacy]);tap('Dismiss');imported(D/'old-family.roto','Before-upgrade.roto');ui.wait(lambda n:n.get('package')==PKG and 'This mod has been retired.' in ui.label(n));node('2 mods loaded');assert retired not in [ui.label(n) for n in ui.tree()]
        before=downloads();tap('Add mod');tap('Browse and download mods');node('7 of 7 mods');tap('Filter by category');tap('Gameplay');tap_search=ui.wait(lambda n:n.get('class')=='android.widget.EditText' and n.get('package')==PKG);ui.tap(tap_search);ui.shell('input','text','Better');
        if b'mInputShown=true' in ui.shell('dumpsys','input_method'):ui.shell('input','keyevent','KEYCODE_BACK')
        node('1 of 7 mods');node('Better Controls');node('By bufferclick · Gameplay · v1.0');node('Better Controls icon');shot('catalogue.png')
        state['damage']=True;tap('Download: Better Controls');node('Not changed: Mod download did not match the catalogue.');state['damage']=False;tap('Download: Better Controls');node('Better Controls: Added to your library.');assert node('In library: Better Controls').get('enabled')=='false';tap('Back');node('3 mods loaded');check_order([better,credits,legacy]);assert downloads()==before
        state['oldSite']=True;start();diff=credits+', Website v1.0 · No verified file';node(diff);check_order([better,diff,legacy]);node('Website version differs for 1 installed mod. No automatic replacement.');assert gets.count(urls[credit])==1 and gets.count(urls[key])==2
        result=dict(source=os.environ['GITHUB_SHA'],siteCards=len(cards),retiredRowRemoved=True,retiredImportRefused=True,retainedOrder=[better,credits,legacy],retainedOff=True,privateInstall=True,corruptFileRejected=True,websiteOlderReported=True,sharedDownloadsUnchanged=True,verifiedPaths=gets)
        (D/'catalogue-device.json').write_text(json.dumps(result,indent=2)+'\n');print('::notice title=Native catalogue on Android::'+json.dumps(result),flush=True)
    finally:
        server.shutdown();server.server_close();ui.adb('reverse','--remove','tcp:18789')
if __name__=='__main__':
    try:check()
    except Exception:
        (D/'failure.png').write_bytes(ui.adb('exec-out','screencap','-p'));print('::error title=Catalogue device check::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-2400:],flush=True);raise
