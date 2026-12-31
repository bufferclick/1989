"""An isolated same-key upgrade. The test transport and signing identity are never published."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import hashlib,json,threading,time,re

def rehearse():
    import device_test as base
    from __main__ import D,ui,adb,shell,consent,screen,INSTALLERS,EDITION,M as player
    pkg='app.buffer.n1989.player.rehearsal';blob=(D/('fixture-'+EDITION+'.apk')).read_bytes();digest=hashlib.sha256(blob).hexdigest();state={'offer':False,'gets':0}
    import sys
    from pathlib import Path
    root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root/'1989roto/tools'))
    from catalogue import release
    releases=[];files={};fixtures=root/'1989/mod-studio/ci/fixtures'
    for name in ('Fast-Intro','Performance-Stats'):
        file=root/'1989/mods'/(name+'.roto');row=release(file,[fixtures/(name+'-26.12.roto')],'roto-compiler-'+EDITION);releases.append(row);files['/'+file.name]=file.read_bytes()
        if name=='Performance-Stats':
            row['requiresPlayer']=EDITION;row['file']=row['file'].replace('roto-compiler-'+EDITION, 'roto-mods-26.18')
    with_browser=release(fixtures/'public-26.22/Better-Controls.roto',[], 'roto-mods-26.18')|{'requiresPlayer':'26.18'}
    files['/Better-Controls.roto']=(fixtures/'public-26.22/Better-Controls.roto').read_bytes()
    def page():
        active=releases[:state['modOffers']]+[with_browser];cards=[]
        for r in active:
            name=r['file'].rsplit('/',1)[1][:-5].replace('-',' ')
            cards.append(dict(id=r['id'],github='bufferclick',title=name,description='A verified test of '+name,category='Gameplay' if r==with_browser else 'Utilities',download=r['file'],version=r['version']))
        mirrors={r['id']:'/packs/'+r['sha256']+'/'+r['file'].rsplit('/',1)[1] for r in active}
        for path in mirrors.values():files[path]=files['/'+path.rsplit('/',1)[1]]
        return dict(schema=1,mods=cards,updates=[],playerUpdates=active,siteFiles=mirrors)
    state['modOffers']=0
    send_apk=threading.Event(); send_refs=threading.Event(); send_refs.set()
    ref_requested=threading.Event(); apk_requested=threading.Event(); catalogue_requested=threading.Event()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_GET(self):
            v=EDITION if state['offer'] else '26.13';tag='1989-player-v'+v
            if self.path=='/catalogue.json':
                catalogue_requested.set()
                b=json.dumps(page()).encode()
            elif self.path=='/catalog.json':b=b'null'
            elif self.path=='/official-mods.json':
                b=json.dumps({'schema':1,'tag':'roto-mods-26.18','channel':'stable','playerUpdates':releases[1:state['modOffers']]}).encode()
            elif self.path in files:b=files[self.path]
            elif self.path=='/refs':
                ref_requested.set()
                if not send_refs.wait(30):self.send_error(503);return
                b=json.dumps([{'ref':'refs/tags/'+tag},{'ref':'refs/tags/v26.1399'}]).encode()
            elif self.path=='/releases/v'+v:b=json.dumps(dict(tag_name=tag,draft=False,prerelease=False,assets=[dict(name='1989.apk',state='uploaded',size=len(blob),digest='sha256:'+digest,browser_download_url='https://github.com/bufferclick/1989/releases/download/'+tag+'/1989.apk')])).encode()
            elif self.path=='/1989.apk':
                apk_requested.set()
                if not send_apk.wait(30):self.send_error(503);return
                b=blob;state['gets']+=1
            else:self.send_error(404);return
            self.send_response(200);self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    server=ThreadingHTTPServer(('127.0.0.1',18789),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();adb('reverse','tcp:18789','tcp:18789');ui.PKG=base.M=pkg
    try:
        assert 'Success' in adb('install',D/'fixture-26.13.apk');base.start(pkg,'app.buffer.n1989.studio.ModStudio');base.own('26.13');ui.tap(ui.control('Add mod'));ui.tap(ui.control('Choose .roto files'));ui.file_row('Legacy-Granny.roto');base.own('1 mod loaded');assert state['gets']==0
        activity='app.buffer.n1989.studio.ModStudio'
        # A slow APK must NOT delay discovery, and discovery must NOT enable the installer.
        state['offer']=True;base.start(pkg,activity);base.own('new upd available',timeout=25)
        def button(enabled):return ui.wait(lambda n:n.get('package')==pkg and ui.label(n).lower()=='update' and n.get('enabled')==enabled)
        assert apk_requested.wait(3) and state['gets']==0;button('false');screen('available-before-download.png')
        send_apk.set();button('true');base.own('Version '+EDITION+' is downloaded and verified.',how='prefix')
        # Same known release on cold entry, even with the entire discovery request withheld.
        ui.tap(ui.wait(lambda n:n.get('package')==pkg and ui.label(n).lower()=='later'));ref_requested.clear();send_refs.clear();base.start(pkg,activity)
        base.own('new upd available',timeout=20);assert ref_requested.wait(3);button('true');send_refs.set()
        assert state['gets']==1;ui.tap(button('true'));ui.tap(consent('Update',True,'installer-update.png'))
        end=time.monotonic()+70
        while time.monotonic()<end and not re.search(rf'\bversionCode={int(EDITION[:2])*1000+int(EDITION[3:])}\b',shell('dumpsys','package',pkg)):time.sleep(.5)
        assert re.search(rf'\bversionCode={int(EDITION[:2])*1000+int(EDITION[3:])}\b',shell('dumpsys','package',pkg))
        # Finish the package installer first. On this AVD Open may dismiss to the other 1989
        # side-by-side task. Done, then the *updated package's* MAIN/LAUNCHER intent is unambiguous.
        ui.wait(lambda n:n.get('package') in INSTALLERS and ui.label(n).lower()=='app installed.')
        ui.tap(ui.wait(lambda n:n.get('package') in INSTALLERS and ui.label(n).lower()=='done' and n.get('enabled')=='true'))
        ui.wait(lambda n:n.get('package') in (pkg,player) or 'launcher' in n.get('package','').lower())
        base.start(pkg,'app.buffer.n1989.studio.ModStudio')
        base.own(EDITION);base.own('1 mod loaded');screen('after-self-update.png');assert state['gets']==1
        for name in ('Fast-Intro','Performance-Stats'):
            v='26.13' if name=='Performance-Stats' else '26.12'
            f=fixtures/(name+'-'+v+'.roto');ui.push(f,f.name);ui.tap(ui.control('Add mod'));ui.tap(ui.control('Choose .roto files'));ui.file_row(f.name)
        ui.tap(ui.control('Fast Intro mod, By bufferclick, In use'));ui.tap(ui.control('Turn off'))
        want=['Performance Stats, By bufferclick, In use','Fast Intro mod, By bufferclick, Off','Legacy: Granny, By Buffer, In use']
        def order():return [ui.label(n) for n in ui.tree() if ui.label(n) in want]
        def no_offers():
            ui.control('Add mod',down=False)  # Count action belongs immediately below the library heading.
            labels=[ui.label(n).lower() for n in ui.tree() if n.get('package')==pkg]
            assert not any(s.endswith((' can be updated',', update available')) or s=='update available' for s in labels),labels
        def check_mods():
            ui.tap(ui.control('More options'));ui.tap(ui.control('Check mod updates'))
        assert order()==want;no_offers()
        # Auto-discover only Fast Intro (even though it is off). Stats and Legacy are unmarked.
        state['modOffers']=1;base.start(pkg,activity)
        counts=[ui.label(ui.control('1 mod can be updated'))]
        marked=[s+', update available' for s in want[:2]]
        for label in (want[0],marked[1],want[2]):ui.control(label)
        # Manual discovery adds Stats without replacing either mod yet.
        state['modOffers']=2;check_mods()
        counts.append(ui.label(ui.control('2 mods can be updated',down=False)))
        for label in marked:ui.control(label)
        ui.control(want[-1]);screen('mod-update-badges.png')
        # The per-row offer must review ONLY this row, even while both are eligible.
        ui.tap(ui.control('Review update: Performance Stats',down=False));base.own('Update this mod?')
        ui.wait(lambda n:n.get('package')==pkg and 'Performance Stats: v1.1 →' in ui.label(n) and 'Fast Intro' not in ui.label(n));shell('input','keyevent','KEYCODE_BACK');ui.control(marked[1])
        ui.tap(ui.control('2 mods can be updated',down=False));base.own('Update 2 mods?');ui.shell('input','keyevent','KEYCODE_BACK');ui.control(marked[0]);ui.control(marked[1]);
        ui.tap(ui.control('2 mods can be updated',down=False));base.own('Update 2 mods?');ui.tap(ui.wait(lambda n:n.get('resource-id','').endswith('/button1') and ui.label(n).casefold()=='update'));base.own('2 mods updated');assert order()==want
        base.start(pkg,activity);base.own('2 mods updated');ui.tap(ui.control('Details'))
        ui.wait(lambda n:n.get('package')==pkg and all(v in ui.label(n) for v in ['Performance Stats: v1.1 → v','Fast Intro mod: v','Sign and install']))
        ui.tap(ui.control('OK'));screen('mods-updated.png');ui.tap(ui.control('Dismiss'));assert order()==want
        no_offers()
        for index,row in enumerate(reversed(releases)):
            ui.tap(ui.control(want[index]));ui.tap(ui.control('Mod details'));ui.wait(lambda n:row['bundleId'] in ui.label(n) and ('v'+row['version']) in ui.label(n));ui.tap(ui.control('OK'))
        final_order=order();assert final_order==want
        check_mods();base.own('Checked 3 installed mods. No website version for: Legacy: Granny');no_offers()
        print('::notice title=Installed mod update notices::'+json.dumps(dict(counts=counts,marked=marked,clearedAfterUpdate=True)),flush=True)
        # A first install from the native browser never starts a browser/Files or writes to Downloads.
        ui.tap(ui.control('Add mod'));ui.tap(ui.control('Published mods'));base.own('Published mods')
        ui.tap(ui.wait(lambda n:n.get('package')==pkg and n.get('class')=='android.widget.EditText'));shell('input','text','Better');shell('input','keyevent','KEYCODE_ENTER')
        base.own('1 of 3 mods');ui.tap(base.own('Filter by category'));ui.tap(ui.control('Gameplay'));base.own('Better Controls');base.own('A verified test of Better Controls');screen('native-catalogue.png')
        ui.tap(base.own('Install: Better Controls'));base.own('Better Controls: Added to your library.');ui.wait(lambda n:n.get('package')==pkg and n.get('content-desc')=='In library: Better Controls' and n.get('enabled')=='false');assert not shell('ls','/sdcard/Download').splitlines().count('Better-Controls.roto')
        ui.tap(ui.control('Back'));base.own('4 mods loaded');ui.tap(ui.control('Better Controls, By bufferclick, In use'));ui.tap(ui.control('Remove mod'));ui.tap(ui.wait(lambda n:n.get('package')==pkg and n.get('resource-id','').endswith('/button1') and ui.label(n).casefold()=='remove'));assert order()==want
        def open_settings():
            ui.tap(ui.control('More options'));ui.tap(ui.control('Updates'))
        def setting(label):return ui.wait(lambda n:n.get('package')==pkg and ui.label(n).lower()==label and n.get('enabled')=='true')
        open_settings();ui.tap(setting('turn auto-check off'))
        # input tap only injects a touch; wait for the visible acknowledgement before
        # deliberately killing the process. Don't race the settings click handler.
        base.own('Automatic checks off.');ref_requested.clear();catalogue_requested.clear()
        base.start(pkg,activity);base.own(EDITION)
        assert catalogue_requested.wait(5),'Cold entry did not reach the fixture server'
        open_settings();setting('turn auto-check on')  # persisted across process death
        assert not ref_requested.wait(1.5),'Checked the player channel on cold entry while opted out'
        ui.tap(setting('check now'));base.own('Up to date · v'+EDITION);assert ref_requested.is_set()
        ui.tap(ui.wait(lambda n:n.get('package')==pkg and ui.label(n).lower()=='ok'))
        print('::notice title=Early player update::new upd available preceded APK bytes with Update disabled; the verified offer survived a cold launch with discovery blocked. Opt-out and manual check observed.')
        return {'optOutAndManual':True,'announcedBeforeApk':True,'installDisabledUntilVerified':True,'knownOfferOnColdEntry':True,'modOrderAfterUpdate':final_order,'updatedBundles':[r['bundleId'] for r in releases],'markedBeforeUpdate':marked,'modOfferCounts':counts,'statsFrom':'1.1','from':'26.13','to':EDITION,'downloads':1,'userConfirmed':True,'libraryPreserved':True,'source':'runner-owned HTTP fixture; real package verifier and Android installer'}
    finally:
        send_apk.set();send_refs.set();ui.PKG=base.M=player;adb('reverse','--remove','tcp:18789');server.shutdown();server.server_close()
