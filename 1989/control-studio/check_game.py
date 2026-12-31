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
    r.ui.push(f,f.name);r.add(f.name);r.own('Update this mod?');r.shell('input','keyevent','KEYCODE_BACK');r.own('Import cancelled.',how='prefix');r.own('Better Controls, By bufferclick, Off');r.add(f.name);r.own('Update this mod?');r.pos('Update');r.own('1 mod updated');r.home();r.own('1 mod updated');r.screen('mods-updated-files.png');r.click('Details');r.own('Better Controls: v0.9 → v1.0',how='prefix');r.click('OK');r.click('Dismiss');r.click('Better Controls, By bufferclick, Off');r.click('Turn on')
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
        r.base.start(pkg,r.STATS_ACTIVITY);title(pkg);start_room(r,pkg,intro)
    else:play('stock-layout')
    from live_device import check as observe_live
    installed=r.installed_copy(pkg);on=r.identity(installed);initial=intro.frame(pkg,'original-controls',intro.HUD,intro.STICK)
    out=observe_live(r,pkg,intro,on,initial)
    r.click('Better Controls, By bufferclick, In use');r.click('Turn off');sign(0,'Update');play('disabled-controls');pause(63,60,'disabled-pause');intro.tap(pkg,719,383)
    from layout_experiment import CHOOSER_BOXES
    intro.frame(pkg,'stock-editor-restored',r.base.REFS.parent/'layout-menu/layout-after-7s.png',(CHOOSER_BOXES[0],(28,622,165,667)));out['stockEditorRestored']=True
    # Exercise the *next* evidence contract during 26.21-source rehearsals too.
    # Never issue this as a passing replacement receipt for the historical editor.
    sys.path.insert(0,str(ROOT/'1989/mod-studio/publish'));from feature_evidence import observed
    observed('better-controls',dict(out,edition='26.22'))
    out.update(edition=r.EDITION,source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']))
    (r.OUT/'better-controls.json').write_text(json.dumps(out,indent=2)+'\n')
    if held_failure is not None:raise AssertionError('Held-gesture regression did not pass') from held_failure
if __name__=='__main__':
    try:check(held=sys.argv[1:]==['--held-gesture'])
    except Exception:
        print('::error title=Better Controls check::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-2300:],flush=True);r.screen('controls-failure.png')
        # Fixed counters, no private logcat contents. Distinguish a missing text
        # receiver/animation from a correctly dispatched but misplaced control.
        pid=r.shell('pidof',r.COPY)
        if re.fullmatch(r'\d+',pid):
            logs=r.adb('logcat','--pid',pid,'-d','-v','raw','Unity:V','RotoControls:W','*:S');patterns={'missingReceiver':r'SendMessage.*(?:not found|no receiver|not present)', 'missingClip':r'animation (?:state|clip).*?(?:not found|could not be played)', 'missingMethod':r'MissingMethod|InvalidOperationException', 'nullReference':r'NullReferenceException'}
            print('::notice title=Stopped gameplay layout::'+json.dumps({k:len(re.findall(v,logs,re.I)) for k,v in patterns.items()}),flush=True)
        raise
