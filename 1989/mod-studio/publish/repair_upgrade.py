"""Exercise 26.20's real click/picker paths before its game host is replaced.
No private-directory access, preference injection, reinstall, or debug APK.
"""
import time


def seed(r):
    from check_settings_file import export,select
    from local_game import shop,title
    game=r.COPY; intro=r.intro_tools();r.base.start(r.M,'app.buffer.n1989.studio.ModStudio');r.own('26.20');doc=export()
    # Make a non-default local balance and purchase using the old *public*
    # edition's document import, and observe them in the old Unity Shop.
    r.shell('mv','/sdcard/Download/global.settings','/sdcard/Download/pristine.settings')
    doc['decimals']['goldCoins']=937.;doc['integers']['grandpaOptionPurchased']=1
    select(doc,'populated.settings');r.own('Imported global.settings.',how='prefix');r.base.start(game,r.STATS_ACTIVITY);title(game);shop(game,'old-owned',937,unlocked=True)
    intro.tap(game,340,390);intro.frame(game,'old-options',r.base.REFS/'after-play-8s.png',((815,222,941,253),(626,25,827,67)))
    time.sleep(1);intro.tap(game,870,240);intro.frame(game,'old-visuals',r.base.REFS/'after-visuals.png',((60,36,217,82),(621,24,831,72)))
    time.sleep(1);intro.tap(game,720,674);time.sleep(1);intro.tap(game,720,498)
    node=lambda text:r.ui.wait(lambda n:n.get('package')==game and n.get('text')==text,timeout=20)
    # Do not force a Vulkan command-line to fake a persisted setting. This AVD
    # needs the same Android-advertised feature that made the old button visible.
    r.ui.tap(node('Vulkan'));node('Current selection: Vulkan. Changes take effect next time the game starts.')
    r.ui.tap(node('Close'));r.shell('input','keyevent','KEYCODE_HOME');r.shell('am','force-stop',game)
    # No need to deliberately crash the user's previous copy. The stored choice,
    # selected package and populated Shop now go through a normal signed update.
    return {'beforeBalance':937,'beforeOwned':True,'oldSavedRenderer':'Vulkan'}


def restored(r,observed):
    from check_settings_file import export
    from local_game import shop,title
    shop(r.COPY,'new-owned',937,unlocked=True);r.home();again=export()
    assert again['decimals']['goldCoins']==937 and again['integers']['grandpaOptionPurchased']==1
    r.base.start(r.COPY,r.STATS_ACTIVITY);title(r.COPY)
    # Open the new page and check Auto in the same game. Keeping the old pixels or
    # the package ID without the playable progress would not satisfy this check.
    tap=lambda x,y:r.intro_tools().tap(r.COPY,x,y);intro=r.intro_tools()
    tap(340,390);intro.frame(r.COPY,'repaired-options',r.base.REFS/'after-play-8s.png',((815,222,941,253),(626,25,827,67)));time.sleep(1);tap(870,240);intro.frame(r.COPY,'repaired-visuals',r.base.REFS/'after-visuals.png',((60,36,217,82),(621,24,831,72)));time.sleep(1);tap(1274,64);time.sleep(1);tap(445,384)
    r.ui.wait(lambda n:n.get('package')==r.COPY and n.get('text')=='Selected: Auto')
    observed.update(afterBalance=937,afterOwned=True,newSelectedRenderer='Auto',coldPlayable=True)
    r.base.start(r.COPY,r.STATS_ACTIVITY);title(r.COPY)


def preflight():
    """Production 26.20 → working tree at the SAME versionCode. This only tests
    data retention, not discovery, an OTA, a version bump or a public release.
    Reuse the ordinary build and signer already produced by the build job.
    """
    import hashlib,json,os,sys,zipfile
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]
    sys.path[:0]=[str(root/d) for d in ('local-game','mod-studio/ci')]
    import device_studio as r
    from local_game import title,enter_hud,shop
    from check_settings_file import select
    temp=Path(os.environ['RUNNER_TEMP']);previous=temp/'issued-26.20/1989.apk';candidate=r.MANAGER
    assert r.M=='app.buffer.n1989.player' and r.EDITION=='26.20'
    assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and r.shell('getprop','ro.kernel.qemu')=='1'
    issued=json.loads((root/'checks/results/mod-studio/v26.20/record.json').read_bytes())['manager']
    old=r.identity(previous);new=r.identity(candidate)
    for field in ('package','signerSha256','versionCode','versionName'):
        assert old[field]==new[field]==issued[field],field
    assert old['sha256']==issued['sha256']!=new['sha256'] and old['bytes']==issued['bytes']
    r.D=r.base.D=temp/'retention';r.OUT=r.base.OUT=r.D/'frames';r.OUT.mkdir(parents=True)
    r.install_stock(r.APK);r.shell('svc','wifi','disable');r.shell('svc','data','disable')
    assert 'Success' in r.adb('install',previous);r.home()
    def sign(action):
        r.ui.tap(r.tap_sign(0,action));r.opened_game(r.COPY);title(r.COPY)
        apk=r.installed_copy(r.COPY);identity=r.identity(apk)
        with zipfile.ZipFile(apk) as game, zipfile.ZipFile(candidate if action=='Update' else previous) as manager:
            member=json.loads(manager.read('assets/frame-meter.json'))['member'];assert game.read(member)==manager.read('assets/frame-meter.bin')
        assert identity['package']==r.COPY and identity['launcher']==r.STATS_ACTIVITY and identity['signerSha256'] not in ([r.CERT],issued['signerSha256'])
        return identity
    before=sign('Install');enter_hud(r.COPY,r.intro_tools(),'before-update');r.shell('input','keyevent','KEYCODE_HOME');time.sleep(1.5)
    obs=seed(r);assert 'Success' in r.adb('install','-r',candidate);r.home()
    same=r.shell('pm','path',r.COPY).removeprefix('package:');assert same.startswith('/data/app/') and r.shell('sha256sum',same).split()[0]==before['sha256']
    # The installed old host has replacement semantics. Do not offer a new
    # player's "partial import" guarantee against it or launch it to inspect this.
    r.more('Global settings file');r.ui.wait(lambda n:n.get('package')==r.M and 'Export only:' in r.ui.label(n));assert not any(n.get('package')==r.M and r.ui.label(n).lower()=='import' for n in r.ui.tree());r.shell('input','keyevent','KEYCODE_BACK')
    after=sign('Update');assert before['sha256']!=after['sha256'] and before['signerSha256']==after['signerSha256']
    restored(r,obs)
    # A partial document must not reset the unrelated option we purchased earlier.
    r.home();partial=dict(format='1989.global.settings/1',game='Granny: Legacy Mobile 1.3.3',decimals={'goldCoins':852.},integers={},switches={},text={})
    select(partial,'one-setting.settings');r.own('Imported global.settings.',how='prefix');r.base.start(r.COPY,r.STATS_ACTIVITY);shop(r.COPY,'partial-retained-purchase',852,unlocked=True)
    obs.update(source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']),oldPlayer=old['sha256'],devPlayer=new['sha256'],oldGame=before['sha256'],newGame=after['sha256'],gamePackage=after['package'],gameSigner=after['signerSha256'],partialBalance=852,partialKeptOwnership=True,scope='Non-publishing same-version Android -r from public 26.20 on a disposable device. Not an OTA or an observation of the reported handset.')
    print('::notice title=Populated 26.20 repair upgrade::'+json.dumps(obs),flush=True)


if __name__=='__main__':
    import traceback
    try:preflight()
    except Exception:
        print('::error title=Populated repair trial::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-2500:],flush=True);raise
