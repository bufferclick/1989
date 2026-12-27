"""Separate native live saves from a build preset: the former must not replace an APK."""
import json,math,os,re,sys,time,traceback,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'1989/mod-studio/ci'))
import device_studio as r
from local_game import title,move_stock_stick,_stick,enter_hud,live_chooser


def check(*,held=False):
    assert r.M=='app.buffer.n1989.player.rehearsal';r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home()
    held_failure=None
    if held:
        from held_gesture import install_probe
        install_probe()  # no package installer/verification window during a held gesture
    f=r.OUT/'Better-Controls.roto';old=r.D/'Before-Controls.roto'
    with zipfile.ZipFile(f) as src,zipfile.ZipFile(old,'w') as dst:
        dst.comment=src.comment
        for name in src.namelist():
            b=src.read(name);dst.writestr(name,json.dumps(json.loads(b)|dict(version='0.9')).encode() if name=='manifest.json' else b)
    r.ui.push(old,old.name);r.add(old.name);r.click('Better Controls, By bufferclick, In use');r.click('Turn off')
    r.ui.push(f,f.name);r.add(f.name);r.own('1 mod updated');r.home();r.own('1 mod updated');r.screen('mods-updated-files.png');r.click('Details');r.own('Better Controls: v0.9 → v1.0',how='prefix');r.click('OK');r.click('Dismiss');r.click('Better Controls, By bufferclick, Off');r.click('Turn on')
    print('::notice title=Files update receipt::An installed, disabled Better Controls 0.9 was replaced by 1.0. The receipt survived re-entry, showed old and new versions, and dismissal preserved the off state.',flush=True)
    pkg=r.COPY;intro=r.intro_tools()
    def sign(n,kind):r.ui.tap(r.tap_sign(n,kind));r.opened_game(pkg);title(pkg)
    def play(label):intro.tap(pkg,*intro.start_to_tips(pkg,label));intro.frame(pkg,label+'-hud',intro.HUD,((136,96,194,228),))
    def pause(x,y,label):intro.tap(pkg,x,y);intro.frame(pkg,label+'-pause',intro.PAUSE,intro.OPTIONS)
    sign(1,'Install')
    if held:
        from held_gesture import start_room,check_held
        try:start_room(r,pkg,intro);check_held(pkg,intro)
        except Exception as exc:
            held_failure=exc;r.screen('gesture-stopped.png');print('::error title=Held gesture::'+str(exc)[:1600],flush=True)
        # Fresh game session for the independent placement tests, no library edits.
        r.base.start(pkg,r.STATS_ACTIVITY);title(pkg);play('after-held-test')
    else:play('stock-layout')
    from installed_faces import check as installed_faces
    installed=r.installed_copy(pkg);on=r.identity(installed);selectors=installed_faces(r.APK,installed)
    original,shifted=move_stock_stick(pkg,intro,'Left-Middle.roto','enabled-live',better=True)
    r.base.start(pkg,r.STATS_ACTIVITY);cold=_stick(enter_hud(pkg,intro,'enabled-live-cold'));assert math.dist(shifted,cold)<=6
    same=r.identity(r.installed_copy(pkg));assert on==same,'A setting edit changed the installed game'
    print('::notice title=Same installed game position::'+json.dumps(dict(apk=on['sha256'],original=original,moved=shifted,cold=cold)),flush=True)
    # Explicitly reset stock settings on THIS fresh emulator before testing a seeded build preset.
    def options(label):intro.tap(pkg,719,383);live_chooser(pkg,label)
    pause(63,60,'original');options('enabled-game-owned-editor');intro.tap(pkg,720,512);live_chooser(pkg,'enabled-game-reset');intro.tap(pkg,99,655);intro.frame(pkg,'after-reset-options',intro.PAUSE,intro.OPTIONS);intro.tap(pkg,945,493)
    reset=_stick(intro.frame(pkg,'after-reset-hud',intro.HUD,intro.STICK));assert math.dist(original,reset)<=8
    r.home();r.click('Better Controls, By bufferclick, In use');r.click('Edit build preset')
    def node(text):return r.ui.wait(lambda n:n.get('package')==r.M and text in (n.get('text'),n.get('content-desc')),timeout=25)
    def bounds(n):return tuple(map(int,re.findall(r'-?\d+',n.get('bounds'))))
    def center(n):x,y,u,v=bounds(n);return ((x+u)//2,(y+v)//2)
    from preset_faces import check as check_faces
    node('Save build preset');faces=check_faces(r);before=center(node('Pause control'));target=(1070,455);r.shell('input','swipe',*map(str,(*before,*target,380)));time.sleep(.3)
    moved=center(node('Pause control'));assert max(abs(a-b) for a,b in zip(moved,target))<12,(before,moved)
    # Apply-to-all changes the scalar, never moves other controls to the selected centre.
    r.ui.tap(node('Apply to all buttons'))
    def changeSlider(prefix,fraction):
        n=r.ui.wait(lambda n:n.get('package')==r.M and n.get('class')=='android.widget.SeekBar' and n.get('content-desc','').startswith(prefix));x,y,u,v=bounds(n);r.shell('input','tap',str(round(x+(u-x)*fraction)),str((y+v)//2));time.sleep(.3)
        return r.ui.wait(lambda n:n.get('package')==r.M and n.get('class')=='android.widget.SeekBar').get('content-desc')
    scale=changeSlider('Scale',.72);assert int(re.search(r'\d+',scale)[0])>=145,scale
    r.ui.tap(node('Switch scale or opacity'));alpha=changeSlider('Opacity',.68);assert 48<=int(re.search(r'\d+',alpha)[0])<=86,alpha
    # Inspect a different tile: apply-to-all copied only appearance, not position.
    r.ui.tap(node('Select next control'));assert node(alpha) is not None;r.ui.tap(node('Switch scale or opacity'));assert node(scale) is not None
    # Keep Crouch at its stock appearance as an independent HUD/image witness.
    r.ui.tap(node('Apply to all buttons'));r.ui.tap(node('Reset selected setting'));r.ui.tap(node('Switch scale or opacity'));r.ui.tap(node('Reset selected setting'));r.ui.tap(node('Pause control'))
    print('::notice title=Changed control preview::'+json.dumps(dict(original=before,moved=moved,scale=scale,opacity=alpha)),flush=True)
    r.screen('controls-editor.png');r.ui.tap(node('Save build preset'));r.own(r.count(1));sign(1,'Update');play('better')
    # The old gear must not open Pause. A press towards the right of the enlarged
    # target must open the actual menu; reject the original-sized target or a dead drawing.
    intro.tap(pkg,63,60);time.sleep(.7);frame=intro.frame(pkg,'old-location-still-hud',intro.HUD,((136,96,194,228),))
    from PIL import Image
    assert not r.base.labels_match(frame,Image.open(intro.PAUSE).convert('L'),intro.OPTIONS),'Old gear still opened Pause'
    stock_radius=44;pause(moved[0]+stock_radius+6,moved[1],'enlarged-hit');options('preset-kept-live-editor');r.home();r.click('Better Controls, By bufferclick, In use');r.click('Edit build preset');node('Save build preset');again=center(node('Pause control'));assert max(abs(a-b) for a,b in zip(moved,again))<=2
    print('::notice title=Signed control hit targets::'+json.dumps(dict(former=before,formerIgnored=True,center=moved,enlargedHit=[moved[0]+stock_radius+6,moved[1]],openedPause=True,persisted=again)),flush=True)
    r.ui.tap(node('Cancel'));r.own(r.count(1))
    r.home();r.click('Better Controls, By bufferclick, In use');r.click('Turn off');sign(0,'Update');play('stock-restored');pause(63,60,'restored');intro.tap(pkg,719,383)
    from layout_experiment import CHOOSER_BOXES
    ref=r.base.REFS.parent/'layout-menu/layout-after-7s.png';intro.frame(pkg,'stock-chooser-restored',ref,(CHOOSER_BOXES[0],(28,622,165,667)));assert r.base.foreground()==pkg
    # Rebuild the manager-side draft from the same global.settings that carries
    # stock sensitivity and positioning. Reject corrupted layout before replacing either.
    sys.path.insert(0,str(ROOT/'1989/local-game'));from check_settings_file import export,select as import_file
    r.home();doc=export(custom=True);rows=doc['betterControls'];assert set(rows)=={'Joystick','Settings','Crouch','Main','Drop','Use'}
    sx,sy,size,opacity,movedFlag=rows['Settings'];assert movedFlag and size==int(re.search(r'\d+',scale)[0]) and opacity==int(re.search(r'\d+',alpha)[0]) and max(abs(sx*1440-moved[0]),abs(sy*720-moved[1]))<5
    print('::notice title=Stock controls restored and draft exported::'+json.dumps(dict(stockPause=before,signedOffChooser=True,format=doc['format'],families=sorted(rows),pauseRow=rows['Settings'])),flush=True)
    r.click('Better Controls, By bufferclick, Off');r.click('Turn on')
    def library_editor():r.click('Better Controls, By bufferclick, In use');r.click('Edit build preset');node('Save build preset')
    library_editor();r.ui.tap(node('Reset layout'));r.pos('Reset');r.ui.tap(node('Save build preset'))
    bad=json.loads(json.dumps(doc));bad['betterControls']['Settings'][3]=101;import_file(bad,'invalid-layout.settings');r.own('Not a compatible global.settings',how='prefix')
    library_editor();assert center(node('Pause control'))==before;r.ui.tap(node('Cancel'))
    import_file(doc,'with-layout.settings');r.own('Imported global.settings.',how='prefix');library_editor();assert center(node('Pause control'))==again
    r.ui.tap(node('Pause control'));node(scale);r.ui.tap(node('Switch scale or opacity'));node(alpha);r.ui.tap(node('Cancel'))
    r.shell('mv','/sdcard/Download/global.settings','/sdcard/Download/first-control-export.settings')
    assert export(custom=True)['betterControls']==rows,'Not all six draft rows survived the round trip'
    out=dict(portableLayoutRestored=True,presetFaces=faces,liveSelectors=selectors,sameApkPosition=dict(apk=on['sha256'],coldApk=same['sha256'],stock=original,moved=shifted,cold=cold,reset=reset),scope='Game-owned position on the same installed APK, separately tested build preset and disable',original=before,moved=moved,coldEditor=again,scale=scale,opacity=alpha,oldLocationIgnored=True,enlargedPauseResponded=True,stockEditorRestored=True)
    out.update(edition=r.EDITION,source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']))
    print('::notice title=Better Controls in game::'+json.dumps(out));(r.OUT/'better-controls.json').write_text(json.dumps(out,indent=2)+'\n')
    if held_failure is not None:raise AssertionError('Held-gesture regression did not pass') from held_failure
if __name__=='__main__':
    try:check(held=sys.argv[1:]==['--held-gesture'])
    except Exception:
        print('::error title=Better Controls check::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-2300:],flush=True);r.screen('controls-failure.png');raise
