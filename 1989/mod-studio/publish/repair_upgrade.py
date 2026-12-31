"""Exercise the public predecessor, then update it and the game in place.
Only on a disposable AVD: no private-data access, preference injection or uninstall.
"""
import json
import re
import time
from upgrade_pair import POPULATED_FROM


def settings_activity_only(events, package, launcher):
    """Require evidence of the document/reset Activity, not just an absence of errors."""
    starts = [line for line in events.splitlines() if package+'/' in line and re.search(
        r'\b(?:am|wm)_(?:create_activity|restart_activity|resume_activity|new_intent|on_(?:create|resume)_called)\b', line)]
    assert any('app.buffer.n1989.game.SettingsFileActivity' in line for line in starts), 'No settings activity observed'
    assert not any(launcher in line or 'com.unity3d.player.UnityPlayerActivity' in line for line in starts), 'Unity opened during a settings-only transfer'


def without_unity(r, action):
    r.shell('am','force-stop',r.COPY)
    r.adb('logcat','-b','events','-c')
    result = action()
    settings_activity_only(r.adb('logcat','-b','events','-d','-v','brief'), r.COPY, r.STATS_ACTIVITY)
    return result


def plain_prompt(r):
    # Opening the confirmation is not yet consent to sign. A cold activity redraw
    # can discard this first tap (public 26.20). Retry only on the positively
    # identified, idle Home page; NEVER retry a confirmation or an installer tap.
    def confirm(n):
        return n.get('package')==r.M and n.get('resource-id','').endswith('/button1') and r.ui.label(n).casefold()=='sign plain copy' and n.get('enabled')=='true'
    # Read the *same* positive action at stable bounds. A single tree dump
    # during the cold manager's rotation/relayout can point at empty space.
    # This does not re-tap a confirmation or grant installation permission.
    def stable(button):
        previous=button.get('bounds')
        for _ in range(3):
            nodes=r.ui.tree();current=r.ui.find(nodes,confirm)
            assert current is not None and any(n.get('package')==r.M and r.ui.label(n)=='Sign without mods?' for n in nodes),'Plain sign dialog left the foreground'
            if previous==current.get('bounds') and r.base.foreground()==r.M:return current
            previous=current.get('bounds')
        raise RuntimeError('Plain sign confirmation did not settle')
    r.click(r.count(0))
    try: button=r.ui.wait(confirm,timeout=10)
    except AssertionError:
        nodes=r.ui.tree()
        prompt=r.ui.find(nodes,confirm)
        if prompt is not None:return stable(prompt)
        home=r.ui.find(nodes,lambda n:n.get('package')==r.M and r.ui.label(n)==r.count(0) and n.get('clickable')=='true' and n.get('enabled')=='true')
        assert home is not None and r.base.foreground()==r.M and not any(n.get('resource-id','').endswith(('/alertTitle','/button1','/button2')) for n in nodes), 'Not the idle zero-mod Home page'
        assert any(n.get('package')==r.M and r.ui.label(n)=='0 mods loaded' for n in nodes)
        r.ui.tap(home);button=r.ui.wait(confirm)
    return stable(button)


def seed(r, edition="26.20"):
    from check_settings_file import export,select
    from local_game import shop,title
    assert edition in POPULATED_FROM.values()
    game=r.COPY; intro=r.intro_tools();r.home(edition);doc=export(name='pristine.settings')
    # Set up this test wallet through the OLD public edition's complete document.
    # Check both the number and ownership independently in the actual Unity Shop.
    doc['decimals']['goldCoins']=937.;doc['integers']['grandpaOptionPurchased']=1
    def import_wallet():
        select(doc,'populated.settings');r.own('Imported global.settings.',how='prefix')
    if edition=='26.22':
        # Do not kill the just-finished document Activity after its successful
        # import. Stop the previously backgrounded Unity FIRST; then exercise
        # the issued player's actual Play action with the staged old wallet.
        without_unity(r,import_wallet);r.click('Play installed game');r.opened_game(game)
    else:
        import_wallet();r.base.start(game,r.STATS_ACTIVITY)
    title(game);shop(game,'old-owned',937,unlocked=True)
    if edition!='26.20':
        # This public predecessor already correctly refuses Vulkan. Keep an
        # actually selectable, non-default renderer across the game update.
        # Shop has already returned to the verified title in this session.
        node=renderer_from_title(r,'prior') if edition=='26.22' else new_renderer_page(r,'prior');r.ui.tap(node('OpenGL ES 3'));node('Selected: OpenGL ES 3');r.ui.tap(node('Close'))
    else:
        intro.tap(game,340,390);intro.frame(game,'old-options',r.base.REFS/'after-play-8s.png',((815,222,941,253),(626,25,827,67)))
        time.sleep(1);intro.tap(game,870,240);intro.frame(game,'old-visuals',r.base.REFS/'after-visuals.png',((60,36,217,82),(621,24,831,72)))
        time.sleep(1);intro.tap(game,720,674);time.sleep(1);intro.tap(game,720,498)
        node=lambda text:r.ui.wait(lambda n:n.get('package')==game and n.get('text')==text,timeout=20)
        # Do not force a Vulkan command-line to fake a persisted setting. This AVD
        # needs the same Android-advertised feature that made the old button visible.
        r.ui.tap(node('Vulkan'));node('Current selection: Vulkan. Changes take effect next time the game starts.')
        r.ui.tap(node('Close'))
    r.shell('input','keyevent','KEYCODE_HOME');r.home(edition)
    # Use a non-destructive path offered by this public predecessor.
    # Do not start the old game with the unsupported selection, even on the AVD.
    doc=without_unity(r,lambda:export(name='before-player-update.settings'))
    assert doc['decimals']['goldCoins']==937 and doc['integers']['grandpaOptionPurchased']==1
    return doc


def new_renderer_page(r, label):
    r.base.start(r.COPY,r.STATS_ACTIVITY)
    return renderer_from_title(r,label)


def renderer_from_title(r, label):
    """Navigate the *current* Unity session, without replacing or restarting it."""
    game=r.COPY;intro=r.intro_tools()
    # Preserve the actual title for THIS step instead of overwriting current-title.png
    # on subsequent cold/Shop visits. Same normal-brightness title matcher and tap.
    try:r.base.get_frame(game,label+'-title.png',r.base.REFS/'before-play.png',r.base.TITLE)
    except RuntimeError:
        # A later cold title can fail even after a successful installer handoff.
        # Capture the current foreground image, not a previous launch's last-frame.png.
        from read_game_frame import stopped_title
        stopped_title(r,label)
        raise
    time.sleep(.8)
    intro.tap(game,340,390);intro.frame(game,label+'-options',r.base.REFS/'after-play-8s.png',((815,222,941,253),(626,25,827,67)))
    time.sleep(1);intro.tap(game,870,240);intro.frame(game,label+'-visuals',r.base.REFS/'after-visuals.png',((60,36,217,82),(621,24,831,72)))
    time.sleep(1);intro.tap(game,1274,64);time.sleep(1);intro.tap(game,445,384)
    return lambda text:r.ui.wait(lambda n:n.get('package')==game and n.get('text')==text)


def installer_renderer(r, pid):
    """Read, never set, the 26.21 user's GLES choice on the 26.22 installer handoff."""
    game=r.COPY
    def same_session():
        assert re.fullmatch(r'\d+',pid) and r.base.foreground()==game and r.shell('pidof',game)==pid, 'Updated game left its installer-launched process'
    same_session()
    node=renderer_from_title(r,'installer-handoff')
    def line(prefix):
        return r.ui.wait(lambda n:n.get('package')==game and n.get('text','').startswith(prefix)).get('text')[len(prefix):]
    selected=line('Selected: ');active=line('Active: ')
    same_session();r.screen('installer-handoff-renderer.png')
    result=dict(pid=int(pid),selected=selected,active=active)
    print('::notice title=Renderer on game Update handoff::'+json.dumps(result),flush=True)
    # A GLES context on Auto doesn't prove that the user's selection survived.
    assert selected=='OpenGL ES 3' and re.match(r'OpenGL ES 3\.\d+\b',active),result
    r.ui.tap(node('Close'));same_session()
    return result


def restored(r,observed,*,cold_pid=None):
    from check_settings_file import export
    from local_game import shop
    shop(r.COPY,'new-owned',937,unlocked=True)
    if cold_pid is not None:
        # Shop returns to the title. Play through in THIS first cold process
        # before exporting, changing the renderer, or starting any other game.
        from hashlib import sha256
        from local_game import enter_hud
        game=r.COPY;intro=r.intro_tools()
        def same():assert r.base.foreground()==game and r.shell('pidof',game)==str(cold_pid), 'Cold Shop/play changed processes'
        same();hud=enter_hud(game,intro,'first-cold-hud');same();intro.tap(game,63,60)
        pause=intro.frame(game,'first-cold-pause',intro.PAUSE,intro.OPTIONS);same()
        observed['coldGameplay']=dict(pid=cold_pid,hudSha256=sha256(hud).hexdigest(),pauseSha256=sha256(pause).hexdigest())
        print('::notice title=First cold gameplay after Update::'+json.dumps(observed['coldGameplay']),flush=True)
    r.home();again=export(name='after-game-update.settings')
    assert again['decimals']['goldCoins']==937 and again['integers']['grandpaOptionPurchased']==1
    print('::notice title=Updated Shop and settings export::'+json.dumps(dict(coins=again['decimals']['goldCoins'],grandpaOptionPurchased=again['integers']['grandpaOptionPurchased'],shopMatched=True)),flush=True)
    expected='Auto' if observed['oldSavedRenderer']=='Vulkan' else 'OpenGL ES 3'
    node=new_renderer_page(r,'repaired');node('Selected: '+expected)
    observed.update(afterBalance=937,afterOwned=True,newSelectedRenderer=expected,coldPlayable=True)
    # Positive control: reset a non-default choice, not Auto -> Auto. Check every
    # exported setting either side of the reset, without Unity running in between.
    r.ui.tap(node('OpenGL ES 3'));node('Selected: OpenGL ES 3');r.ui.tap(node('Close'))
    r.shell('input','keyevent','KEYCODE_HOME');r.home()
    before=without_unity(r,lambda:export(name='before-renderer-reset.settings'))
    def reset():
        r.more('Reset game renderer');r.own('Reset renderer to Auto?');r.pos('Reset renderer')
        r.own('Renderer reset to Auto. Saves were not changed.');r.pos('OK')
    without_unity(r,reset)
    assert without_unity(r,lambda:export(name='after-renderer-reset.settings'))==before
    node=new_renderer_page(r,'reset');node('Selected: Auto');r.ui.tap(node('Close'))
    # Return at a matched title, not a renderer dialog or an options screen.
    r.base.start(r.COPY,r.STATS_ACTIVITY);from local_game import title
    title(r.COPY)
    observed.update(resetFrom='OpenGL ES 3',resetTo='Auto',resetKeptExport=True)


def check_players(old, new, issued, edition):
    from upgrade_pair import edition_code
    prior='26.20' if edition=='26.20' else POPULATED_FROM[edition]
    assert (old['package'], old['versionName'], old['versionCode']) == ('app.buffer.n1989.player',prior,edition_code(prior))
    for k in ('package','versionName','versionCode','signerSha256','sha256','bytes'):
        assert old[k] == issued[k], 'Not the issued '+prior+': '+k
    assert len(old['signerSha256'])==1 and new['signerSha256']==old['signerSha256'] and new['package']==old['package']
    assert (new['versionName'],new['versionCode'])==(edition,edition_code(edition)) and new['sha256']!=old['sha256']


def preflight():
    """Same-key staged player replacement. This is separate from production OTA.
    Older editions retain their own immutable predecessor and controls.
    """
    import os,sys,zipfile
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]
    sys.path[:0]=[str(root/d) for d in ('local-game','mod-studio/ci','spawn-build')]
    import device_studio as r
    from local_game import title,enter_hud,shop
    from check_settings_file import export,select,GROUPS
    from title_observation import record as record_title
    prior='26.20' if r.EDITION=='26.20' else POPULATED_FROM[r.EDITION]
    temp=Path(os.environ['RUNNER_TEMP']);previous=temp/('issued-'+prior)/'1989.apk';candidate=r.MANAGER
    assert r.M=='app.buffer.n1989.player'
    assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and r.shell('getprop','ro.kernel.qemu')=='1'
    issued=json.loads((root/f'checks/results/mod-studio/v{prior}/record.json').read_bytes())['manager']
    old=r.identity(previous);new=r.identity(candidate)
    check_players(old,new,issued,r.EDITION)
    r.D=r.base.D=temp/'retention';r.OUT=r.base.OUT=r.D/'frames';r.OUT.mkdir(parents=True)
    r.install_stock(r.APK);r.shell('svc','wifi','disable');r.shell('svc','data','disable')
    if prior=='26.22':r.shell('setprop','log.tag.RotoStartup','DEBUG')
    assert 'Success' in r.adb('install',previous);r.home(prior)
    r.shell('dumpsys','SurfaceFlinger','--timestats','-enable')
    def installed(action):
        apk=r.installed_copy(r.COPY);identity=r.identity(apk)
        with zipfile.ZipFile(apk) as game, zipfile.ZipFile(candidate if action=='Update' else previous) as manager:
            member=json.loads(manager.read('assets/frame-meter.json'))['member'];assert game.read(member)==manager.read('assets/frame-meter.bin')
        assert identity['package']==r.COPY and identity['launcher']==r.STATS_ACTIVITY and identity['signerSha256'] not in ([r.CERT],issued['signerSha256'])
        return identity
    original_cold=False
    def sign(action, prior=None):
        nonlocal original_cold
        r.ui.tap(plain_prompt(r));r.ui.tap(r.consent(action,allow=True))
        r.opened_game(r.COPY)
        try:
            title(r.COPY)
        except (AssertionError,RuntimeError):
            # A package can be foreground with a dim/frozen title or an error
            # dialog. Neither is a playable Shop. Preserve that failure EVEN IF
            # the game's settings-only activity can still read its old balance.
            record_title(r,r.COPY,'retention-'+action.lower(),False)
            if prior is None and action=='Install':
                # This is still the PUBLIC old player on an empty AVD. No
                # candidate and NO populated save exist yet. Keep the failed
                # handoff observation; initialize the old game from its actual
                # launcher. A failed *updated* title must never take this path.
                original=installed(action);r.base.start(r.COPY,r.STATS_ACTIVITY);title(r.COPY)
                original_cold=True;return original
            if prior is not None:
                evidence={'playableVerified':False,'source':os.environ['GITHUB_SHA'],'run':int(os.environ['GITHUB_RUN_ID'])}
                try:
                    current=installed(action)
                    assert current['signerSha256']==prior['signerSha256'] and current['sha256']!=prior['sha256']
                    evidence.update(samePackageAndSigner=True,installedGame=current['sha256'])
                    r.home();readback=without_unity(r,lambda:export(name='after-unmatched-title.settings'))
                    evidence.update(exportedWithoutUnity=True,coins=readback['decimals'].get('goldCoins'),grandpaOption=readback['integers'].get('grandpaOptionPurchased'))
                except Exception as err:
                    evidence['settingsCheckIncomplete']=type(err).__name__
                (r.OUT/'unmatched-title-export.json').write_text(json.dumps(evidence,indent=2)+'\n')
                print('::notice title=Save readback after an unmatched title::'+json.dumps(evidence),flush=True)
            raise
        return installed(action)
    before=sign('Install')
    # Initialize the issued predecessor from its launcher. No candidate or populated
    # save exists yet; the installer-first Play check for the successor stays strict.
    if prior=='26.22' and not original_cold:
        from local_game import leave_for_cold
        leave_for_cold(r,r.COPY);r.base.start(r.COPY,r.STATS_ACTIVITY);title(r.COPY)
    if prior=='26.22':
        # The old stable caption can reveal scenery before its Play branch is
        # interactive. Wait for that issued process's real acknowledgement, not
        # a longer sleep or a repeated Play. Failure here is pre-seed, not loss.
        pid=r.shell('pidof',r.COPY);assert re.fullmatch(r'\d+',pid);end=time.monotonic()+32
        while True:
            assert r.base.foreground()==r.COPY and r.shell('pidof',r.COPY)==pid
            trace=r.adb('logcat','--pid',pid,'-d','-v','raw','-s','RotoStartup:D').splitlines()
            if 'Play branch ready' in trace:break
            assert time.monotonic()<end and 'Fail open without Play signal' not in trace,'Public 26.22 did not confirm readiness before seeding'
            time.sleep(.25)
    enter_hud(r.COPY,r.intro_tools(),'before-update');r.shell('input','keyevent','KEYCODE_HOME');time.sleep(1.5)
    populated=seed(r,prior)
    # 26.22 correctly offers Play instead of re-signing an identical game.
    # Change only its display name so the old public player can stage an update
    # for the SAME package, save and zero-mod stack before cancelling it.
    if prior=='26.22':
        r.own('Play installed game');r.ui.tap(r.own('Edit game name and icon'));r.option_prefix('App name:')
        r.ui.tap(r.ui.wait(lambda n:n.get('package')==r.M and n.get('class')=='android.widget.EditText'))
        r.shell('input','text','RetainedGame');r.pos('Apply');r.own('RetainedGame')
    # Leave a staged (but NOT installed) old game, like a cancelled installer.
    # Updating even to a same-version player must not reuse that obsolete host.
    r.ui.tap(plain_prompt(r));r.consent('Update');r.ui.tap(r.consent('Cancel'));r.own('Install game')
    assert 'Success' in r.adb('install','-r',candidate);r.home();r.own(r.count(0))
    same=r.shell('pm','path',r.COPY).removeprefix('package:');assert same.startswith('/data/app/') and r.shell('sha256sum',same).split()[0]==before['sha256']
    r.more('Global settings file')
    if prior=='26.20':
        r.ui.wait(lambda n:n.get('package')==r.M and 'Export only:' in r.ui.label(n));assert not any(n.get('package')==r.M and r.ui.label(n).lower()=='import' for n in r.ui.tree())
    else:r.ui.wait(lambda n:n.get('package')==r.M and r.ui.label(n).lower()=='import')
    r.shell('input','keyevent','KEYCODE_BACK')
    assert without_unity(r,lambda:export(name='after-player-update.settings'))==populated
    r.more('Reset game renderer')
    if prior=='26.20':r.own('This installed game cannot reset its renderer',how='prefix');r.pos('OK')
    else:r.own('Reset renderer to Auto?');r.shell('input','keyevent','KEYCODE_BACK')
    obs=dict(originalNeededColdLaunch=original_cold,beforeBalance=937,beforeOwned=True,oldSavedRenderer='Vulkan' if prior=='26.20' else 'OpenGL ES 3',publicExportWithoutUnity=True,oldHostUnchanged=True,staleInstallerRejected=True,oldHostExportOnly=prior=='26.20',matchingExportedEntries=sum(len(populated[g]) for g in GROUPS))
    after=sign('Update',before);assert before['sha256']!=after['sha256'] and before['signerSha256']==after['signerSha256']
    restored(r,obs)
    # A partial document must not reset the unrelated option we populated earlier.
    r.home();partial=dict(format='1989.global.settings/1',game='Granny: Legacy Mobile 1.3.3',decimals={'goldCoins':852.},integers={},switches={},text={})
    select(partial,'one-setting.settings');r.own('Imported global.settings.',how='prefix')
    if prior!='26.20':r.shell('setprop','log.tag.RotoStartup','DEBUG')
    r.base.start(r.COPY,r.STATS_ACTIVITY);pid=r.shell('pidof',r.COPY)
    # Keep the ordinary first action: match visible title and tap Shop ONCE.
    # Read the process trace only afterwards; no debug-signal wait or rescue.
    try:frame=shop(r.COPY,'partial-retained-purchase',852,unlocked=True)
    except (AssertionError,RuntimeError):
        from read_game_frame import handoff_state
        handoff_state(r,pid,installer=False);record_title(r,r.COPY,'retention-partial-shop',False);raise
    if prior!='26.20':
        from focused_title import read as handoff
        from hashlib import sha256
        obs['partialFirstShop']=handoff(r,pid,native=True)|dict(shopSha256=sha256(frame).hexdigest())
        print('::notice title=Plain first Shop after partial import::'+json.dumps(obs['partialFirstShop']|dict(balance=852,grandpaOwned=True)),flush=True)
    obs.update(source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']),oldPlayer=old['sha256'],devPlayer=new['sha256'],oldGame=before['sha256'],newGame=after['sha256'],gamePackage=after['package'],gameSigner=after['signerSha256'],partialBalance=852,partialKeptOwnership=True,fromEdition=prior,toEdition=r.EDITION,scope=f'Staged Android -r from public {prior} on a disposable device. Not an OTA or an observation of the reported handset.')
    (r.OUT/'save-retention.json').write_text(json.dumps(obs,indent=2)+'\n')
    print(f'::notice title=Populated {prior} repair upgrade::'+json.dumps(obs),flush=True)


if __name__=='__main__':
    import traceback
    try:preflight()
    except Exception:
        print('::error title=Populated repair trial::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-2500:],flush=True);raise
