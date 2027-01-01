"""Real signing screen on an empty older AVD. Never suppress installer confirmation.
An x86-only Oreo image can exercise signing via Files, but cannot run the ARM game.
"""
import hashlib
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

def choose_file(name):
    # Android 11's Recent row has a separate preview hit target and a different
    # multi-select toolbar. Use Downloads and tap the left edge of the filename,
    # not the centre of its wide clickable ancestor (which can reopen Preview).
    docs=r.ui.files
    roots=lambda n:docs(n) and n.get('content-desc') in ('Show roots','Open navigation drawer','Show locations')
    r.ui.tap(r.ui.wait(roots));r.ui.tap(r.ui.wait(lambda n:docs(n) and n.get('text')=='Downloads' and n.get('resource-id','').endswith('/title')))
    title=r.ui.wait(lambda n:docs(n) and n.get('text')==name and n.get('enabled')=='true')
    x,y,xx,yy=map(int,re.findall(r'-?\d+',title.get('bounds')));r.shell('input','tap',str(min(x+6,(x+xx)//2)),str((y+yy)//2))
    deadline=time.monotonic()+28
    while time.monotonic()<deadline:
        nodes=r.ui.tree()
        if not any(docs(n) for n in nodes) and any(n.get('package')==r.M for n in nodes):return
        confirm=next((n for n in nodes if docs(n) and n.get('enabled')=='true' and (r.ui.label(n).lower() in ('open','select','done') or n.get('resource-id','').split('/')[-1] in ('action_menu_select','button_select'))),None)
        if confirm is not None:r.ui.tap(confirm)
    raise AssertionError('Document selection did not return '+name+': '+str(r.ui.desc(nodes)))


def add(name):
    r.ui.push(r.OUT/name,name);r.click('Add mod');r.click('Choose .roto files');choose_file(name)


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
    # Android 11's `pm path` exits 1 while installation is pending. Do not
    # poll a not-yet-installed package with a checked subprocess. Wait for the
    # actual handoff (also required after Update), THEN inspect the installed APK.
    try:
        r.opened_game(r.COPY)  # foreground package, not a gameplay observation
    except AssertionError as err:
        present='package:'+r.COPY in r.shell('pm','list','packages',r.COPY).splitlines()
        raise AssertionError(f'No automatic game handoff; package present={present}, foreground={r.base.foreground()}') from err
    file=r.installed_copy(r.COPY);meta=r.identity(file)
    assert meta['package']==r.COPY and len(meta['signerSha256'])==1 and meta['signerSha256']!=[r.CERT] and meta['minSdk']=='26'
    with zipfile.ZipFile(file) as z:
        config=z.read('assets/1989-game.properties').decode('ascii').splitlines();assert all(s in config for s in expected)
        with zipfile.ZipFile(r.MANAGER) as manager:
            host=json.loads(manager.read('assets/frame-meter.json'));code=z.read(host['member']);assert code==manager.read('assets/frame-meter.bin')
            revision,=[line for line in config if line.startswith('runtimeRevision=')]
            assert revision.rsplit('/',1)[-1]==hashlib.sha256(code).hexdigest()==host['sha256']
    pkg=r.shell('dumpsys','package',r.COPY);dates=re.findall(r'^\s*firstInstallTime=(.+)$',pkg,re.M);assert len(dates)==1
    return dict(package=meta['package'],apk=meta['sha256'],signer=meta['signerSha256'][0],firstInstallTime=dates[0].strip(),config=expected)


def memory_reservation():
    # Bind the reservation to the foreground manager immediately before Sign.
    pid = r.shell('pidof', r.M)
    assert re.fullmatch(r'[1-9]\d*', pid)
    log = r.adb('logcat','-b','main','-d','--pid',pid,'-v','raw','-s','RotoHeapTest:I','*:S')
    held, = re.findall(r'^Held Java bytes=(\d+)$', log, re.M)
    return pid, int(held)


def verified_heap(reservation):
    # These messages must come from the SAME signing process. A YAML setting
    # or a system property alone isn't a measurement of app heap headroom.
    pid, held = reservation
    # Permission Settings and the installer can retire a background manager.
    # Read the verification FROM the process that signed, even if Android has
    # since recreated the Activity. Never substitute the new process's heap.
    log = r.adb('logcat','-b','main','-d','--pid',pid,'-v','raw','-s','RotoSign:D','*:S')
    value, = re.findall(r'^Verified game; heap bytes=(\d+)$', log, re.M)
    maximum = int(value)
    assert 0 <= held < maximum and maximum - held <= 96 * 1024**2, (maximum, held)
    return dict(verifiedHeapBytes=maximum, heldJavaBytes=held, unreservedHeapBytes=maximum-held)


def from_catalogue(site,mod):
    # Exercise the other player-facing source on Android 11. Same reviewed pack
    # bytes, fetched and verified by the manager (never preseed its library).
    import catalogue_device as cat
    pack=next(row for row in site.rows if row['file'].split('/')[-1]==mod)
    title=next(c['title'] for c in site.cards if c['id']==pack['id'])
    total=len(site.cards)+len(site.batch);cat.browse(total);cat.search(title.split()[0],total)
    cat.tap('Install: '+title);cat.node(title+': Added to your library.');cat.tap('Back')
    assert site.paths[pack['id']] in site.gets


def run(api,site=None):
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
        r.ui.push(r.APK,'Original.apk');r.click('Choose original APK');choose_file('Original.apk');r.own('Game APK selected')
    for mod in ('Performance-Stats.roto','Fast-Intro.roto'):
        if site:from_catalogue(site,mod)
        else:add(mod)
    r.own(r.count(2),direction='down')
    row=dict(edition=r.EDITION,run=int(os.environ['GITHUB_RUN_ID']),source=os.environ['GITHUB_SHA'],api=api,abis=abis,heap=r.shell('getprop','dalvik.vm.heapsize'),growthLimit=r.shell('getprop','dalvik.vm.heapgrowthlimit'),sourcePicker=api==26,modSource='catalogue' if site else 'Files',player=r.sha256(r.MANAGER),mods=['Performance Stats','Fast Intro'])
    # Reserve disk only on this empty disposable AVD, outside either app. Remove
    # it before installer consent, which has a separate free-space requirement.
    reserve='/data/local/tmp/1989-test-space';mib=1024**2
    row['ramKiB']=int(re.search(r'^MemTotal:\s*(\d+) kB$',r.shell('cat','/proc/meminfo'),re.M)[1]);assert row['ramKiB']<=({26:1664,30:2176}[api])*1024,row
    # This is the first sign on a fresh AVD. Reading our one PID/tag is enough;
    # Oreo need not allow a shell command to clear system-wide log buffers.
    r.shell('setprop','log.tag.RotoSign','DEBUG')
    try:
        available=free();assert available>1_200_000_000
        blocks=(available-1_200_000_000)//mib;assert 0<=blocks<6400
        import shutil
        assert shutil.disk_usage(os.environ['ANDROID_AVD_HOME']).free>blocks*mib+2*1024**3,'Insufficient disposable runner disk'
        # fallocate can create an unwritten reservation without changing df on
        # the Oreo image. Actually write and sync a bounded file; measure again.
        r.adb('shell','dd','if=/dev/zero','of='+reserve,'bs=1048576','count='+str(blocks),timeout=260);r.shell('sync')
        row['freeBeforeSign']=free();assert 1_100_000_000<row['freeBeforeSign']<1_300_000_000,row
        reservation = memory_reservation()
        r.click(r.count(2));first=prompt(False)
    finally:r.shell('rm','-f',reserve)
    memory = verified_heap(reservation)
    row.update(memory,twoModVerifiedInstaller=True)
    print('::notice title=Constrained verified handoff::'+json.dumps(dict(api=api,freeBeforeSign=row['freeBeforeSign'],**memory)),flush=True)
    if arm:
        r.ui.tap(first);initial=installed(['meter=true','introMode=true','saturation=1.0'])
        r.home()
        mod='Double-Saturation.roto'
        if site:from_catalogue(site,mod)
        else:add(mod)
        reservation = memory_reservation()
        r.click(r.count(3));button=prompt(True)
        assert verified_heap(reservation) == memory
        r.ui.tap(button);updated=installed(['meter=true','introMode=true','saturation=2.0'])
        assert initial['apk']!=updated['apk'] and all(initial[k]==updated[k] for k in ('package','signer','firstInstallTime'))
        row.update(install=initial,update=updated)
    else:
        # No ARM support. Cancel the verified installer; do not force an ABI, grant a
        # test permission, swap libraries or report a gameplay result on this image.
        r.shell('input','keyevent','KEYCODE_BACK');r.own('Install game',direction='down');row['installSkipped']='No ARM game ABI on this AVD'
    print('::notice title=Older Android signing::'+json.dumps(row,separators=(',',':')),flush=True)
    (r.OUT/'older-signing.json').write_text(json.dumps(row,indent=2)+'\n')

if __name__=='__main__':
    try:
        api=int(sys.argv[1])
        if api==30:
            import catalogue_device as cat
            site=cat.Website()
            with site.serve():run(api,site)
        else:run(api)
    except Exception:
        import traceback
        print('::error title=Older Android signing stopped::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-1800:]);raise
