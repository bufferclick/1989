"""An isolated same-key upgrade. The test transport and signing identity are never published."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import hashlib,json,threading,time,re

def rehearse():
    import device_test as base
    from __main__ import D,ui,adb,shell,consent,screen,INSTALLERS,M as player
    pkg='app.buffer.n1989.player.rehearsal';blob=(D/'fixture-26.11.apk').read_bytes();digest=hashlib.sha256(blob).hexdigest();state={'offer':False,'gets':0}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_GET(self):
            v='26.11' if state['offer'] else '26.10';tag='1989-player-v'+v
            if self.path=='/refs':b=json.dumps([{'ref':'refs/tags/'+tag},{'ref':'refs/tags/v26.1199'}]).encode()
            elif self.path=='/releases/v'+v:b=json.dumps(dict(tag_name=tag,draft=False,prerelease=False,assets=[dict(name='1989.apk',state='uploaded',size=len(blob),digest='sha256:'+digest,browser_download_url='https://github.com/bufferclick/1989/releases/download/'+tag+'/1989.apk')])).encode()
            elif self.path=='/1989.apk':b=blob;state['gets']+=1
            else:self.send_error(404);return
            self.send_response(200);self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    server=ThreadingHTTPServer(('127.0.0.1',18789),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();adb('reverse','tcp:18789','tcp:18789');ui.PKG=base.M=pkg
    try:
        assert 'Success' in adb('install',D/'fixture-26.10.apk');base.start(pkg,'app.buffer.n1989.studio.ModStudio');base.own('26.10');ui.tap(ui.control('Add mod'));ui.tap(ui.control('Choose .roto files'));ui.file_row('Legacy-Granny.roto');base.own('1 mod loaded');assert state['gets']==0
        state['offer']=True;base.start(pkg,'app.buffer.n1989.studio.ModStudio');base.own('Update 1989?',timeout=75);assert state['gets']==1
        ui.tap(ui.wait(lambda n:n.get('package')==pkg and ui.label(n).lower()=='update'));ui.tap(consent('Update',True,'installer-update.png'))
        end=time.monotonic()+70
        while time.monotonic()<end and not re.search(r'\bversionCode=26011\b',shell('dumpsys','package',pkg)):time.sleep(.5)
        assert re.search(r'\bversionCode=26011\b',shell('dumpsys','package',pkg))
        # Finish the package installer first. On this AVD Open may dismiss to the other 1989
        # side-by-side task. Done, then the *updated package's* MAIN/LAUNCHER intent is unambiguous.
        ui.wait(lambda n:n.get('package') in INSTALLERS and ui.label(n).lower()=='app installed.')
        ui.tap(ui.wait(lambda n:n.get('package') in INSTALLERS and ui.label(n).lower()=='done' and n.get('enabled')=='true'))
        ui.wait(lambda n:n.get('package') in (pkg,player) or 'launcher' in n.get('package','').lower())
        base.start(pkg,'app.buffer.n1989.studio.ModStudio')
        base.own('26.11');base.own('1 mod loaded');screen('after-self-update.png');assert state['gets']==1
        return {'from':'26.10','to':'26.11','downloads':1,'userConfirmed':True,'libraryPreserved':True,'source':'runner-owned HTTP fixture; real package verifier and Android installer'}
    finally:
        ui.PKG=base.M=player;adb('reverse','--remove','tcp:18789');server.shutdown();server.server_close()
