"""Real signing screen on an empty older AVD. Never suppress installer confirmation.
An x86-only Oreo image can exercise signing via Files, but cannot run the ARM game.
"""
import json
import os
from pathlib import Path
import re
import sys
import time
import zipfile

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'mod-studio/ci'))
# device_studio imports the UI helper by its historical module name 'device'.
import device_studio as r


def free():return int(r.shell('df','-k','/data/local/tmp').splitlines()[-1].split()[-3])*1024

def prompt(update):
    def node(n):
        return ((n.get('package')==r.M and r.ui.label(n).startswith('Could not finish:')) or
                (n.get('package')=='com.android.settings' and r.ui.label(n)=='Allow from this source') or
                (n.get('package') in r.INSTALLERS and r.ui.label(n).lower() in ('update','install') and n.get('enabled')=='true'))
    n=r.ui.wait(node,timeout=420)
    if n.get('package')=='com.android.settings':
        r.ui.tap(n);r.shell('input','keyevent','KEYCODE_BACK');n=r.ui.wait(node,timeout=90)
    if n.get('package')==r.M:raise ValueError(r.ui.label(n))
    assert n.get('package') in r.INSTALLERS
    # Some older installers say "install an update" above a button labelled Install.
    words=' '.join(r.ui.label(n).lower() for n in r.ui.tree() if n.get('package') in r.INSTALLERS)
    assert ('update' in words)==update,('Wrong Android consent screen',words)
    return n


def installed(expected):
    deadline=time.monotonic()+95
    while not r.shell('pm','path',r.COPY).startswith('package:/data/app/'):
        if time.monotonic()>=deadline:raise ValueError('No installed signed game after Android consent')
        time.sleep(.5)
    r.opened_game(r.COPY) # package in foreground; NOT a gameplay observation.
    file=r.installed_copy(r.COPY);meta=r.identity(file)
    assert meta['package']==r.COPY and len(meta['signerSha256'])==1 and meta['signerSha256']!=[r.CERT] and meta['minSdk']=='26'
    with zipfile.ZipFile(file) as z:
        config=z.read('assets/1989-game.properties').decode('ascii').splitlines();assert all(s in config for s in expected)
        with zipfile.ZipFile(r.MANAGER) as manager:
            host=json.loads(manager.read('assets/frame-meter.json'));assert z.read(host['member'])==manager.read('assets/frame-meter.bin')
    pkg=r.shell('dumpsys','package',r.COPY);dates=re.findall(r'^\s*firstInstallTime=(.+)$',pkg,re.M);assert len(dates)==1
    return dict(package=meta['package'],apk=meta['sha256'],signer=meta['signerSha256'][0],firstInstallTime=dates[0].strip(),config=expected)


def run(api):
    assert api in (26,30) and os.environ['RUNNER_ENVIRONMENT']=='github-hosted' and r.M=='app.buffer.n1989.player.rehearsal'
    assert r.shell('getprop','ro.kernel.qemu')=='1' and r.shell('getprop','ro.build.version.sdk')==str(api)
    assert all(not r.shell('pm','list','packages',p) for p in (r.M,r.COPY,r.GAME))
    assert r.identity(r.MANAGER)['minSdk']=='26' and r.sha256(r.APK)=='1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c'
    abis=r.shell('getprop','ro.product.cpu.abilist').split(',');arm=bool({'arm64-v8a','armeabi-v7a'}.intersection(abis));assert api!=30 or arm
    r.shell('wm','size','720x1440');r.shell('wm','density','288');r.shell('settings','put','system','screen_off_timeout','600000');r.shell('input','keyevent','KEYCODE_WAKEUP');r.shell('wm','dismiss-keyguard')
    assert 'Success' in r.adb('install',r.MANAGER,timeout=120)
    if api==30:assert 'Success' in r.adb('install',r.APK,timeout=180)
    r.home()
    if api==26:
        r.ui.push(r.APK,'Original.apk');r.click('Choose original APK');r.ui.file_row('Original.apk');r.own('Game APK selected')
    for mod in ('Performance-Stats.roto','Fast-Intro.roto'):
        r.ui.push(r.OUT/mod,mod);r.add(mod)
    r.own(r.count(2),direction='down')
    row=dict(source=os.environ['GITHUB_SHA'],api=api,abis=abis,heap=r.shell('getprop','dalvik.vm.heapsize'),growthLimit=r.shell('getprop','dalvik.vm.heapgrowthlimit'),sourcePicker=api==26,player=r.sha256(r.MANAGER),mods=['Performance Stats','Fast Intro'])
    # Reserve disk only on this empty disposable AVD, outside either app. Remove
    # it before installer consent, which has a separate free-space requirement.
    reserve='/data/local/tmp/1989-test-space'
    try:
        available=free();assert available>1_200_000_000
        r.shell('fallocate','-l',str(available-1_200_000_000),reserve);row['freeBeforeSign']=free();assert 1_100_000_000<row['freeBeforeSign']<1_300_000_000,row
        r.click(r.count(2));first=prompt(False)
    finally:r.shell('rm','-f',reserve)
    row['twoModVerifiedInstaller']=True
    if arm:
        r.ui.tap(first);initial=installed(['meter=true','introMode=true','saturation=1.0']);r.home()
        mod='Double-Saturation.roto';r.ui.push(r.OUT/mod,mod);r.add(mod);r.click(r.count(3));r.ui.tap(prompt(True));updated=installed(['meter=true','introMode=true','saturation=2.0'])
        assert initial['apk']!=updated['apk'] and all(initial[k]==updated[k] for k in ('package','signer','firstInstallTime'))
        row.update(install=initial,update=updated)
    else:
        # No ARM support. Cancel the verified installer; do not force an ABI, grant a
        # test permission, swap libraries or report a gameplay result on this image.
        r.shell('input','keyevent','KEYCODE_BACK');r.own('Install game',direction='down');row['installSkipped']='No ARM game ABI on this AVD'
    print('::notice title=Older Android signing::'+json.dumps(row,separators=(',',':')),flush=True)
    (r.OUT/'older-signing.json').write_text(json.dumps(row,indent=2)+'\n')

if __name__=='__main__':
    try:run(int(sys.argv[1]))
    except Exception:
        import traceback
        print('::error title=Older Android signing stopped::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-1800:]);raise
