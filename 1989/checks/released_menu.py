"""Bounded, non-interactive observation of the pinned, unmodified APKs on a clean AVD.

Record the real manager states and game frames. A foreground activity, OCR result or changed
pixel hash is NOT a subtitle verdict. A person must compare visible menus across conditions.
"""
import argparse
import contextlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from stock_info import GAME_PAGE, MANAGER, OFFICIAL_FILE, LISTED_BYTES, inspect, sha256

HERE = Path(__file__).resolve().parent
# Reuse only the existing Android Files/UI navigation helpers; never install the proof host.
sys.path.insert(0, str(HERE.parent / 'ci'))
import preview as ui

GAME_HASH = '1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c'
MOD = 'Legacy-Granny.roto'
MOD_HASH = '828f4d82e60c96d6617f10b2dbce904761fc91791812db885967b256d62c5c1f'
TITLE = 'Legacy: Granny'


def manager_release():
    lock = json.loads((HERE / 'stock-manager.json').read_text())
    version, digest = lock['version'], lock['sha256']
    if not re.fullmatch(r'[0-9]{2}\.[1-9][0-9]{0,2}', version) or not re.fullmatch(r'[a-f0-9]{64}', digest):
        raise ValueError('Invalid stock-test manager pin')
    return version, f'1989.{version}.apk', digest


def log(report, out):
    (out/'session.json').write_text(json.dumps(report, indent=2)+'\n')
    game = report['game']
    lines = ['1989 stock-game compatibility observation', '',
             f"Game: {OFFICIAL_FILE} · {game['bytes']} bytes · release v1.3.3",
             'Game APK SHA-256: '+game['sha256'], 'Verified APK signer SHA-256: '+', '.join(game['signerSha256']),
             f"Android package: {game['package']} · version {game['versionName']} ({game['versionCode']})",
             f"Min/target SDK: {game['minSdk']} / {game['targetSdk']}; launcher: {game['launcher']}",
             'APK ABIs: '+', '.join(game['packagedAbis']), f"Unity / IL2CPP libraries: {game['unityLibrary']} / {game['il2cppLibrary']}",
             f"Manifest ROTO_API name / MENU_SUBTITLE name: {game['rotoMetadataNamePresent']} / {game['menuSubtitleMetadataNamePresent']}",
             'Source: user-provided GitHub release. Filename and size match the Game Jolt mobile listing; no independent developer checksum was supplied.',
             '', f"Manager: 1989.{report['manager']['versionName']}.apk · SHA-256 {report['manager']['sha256']}", MOD+' · SHA-256 '+report['modSha256']]
    if 'managerBuild' in report:
        lines += ['Manager source: '+report['managerChannel']+' · '+report['managerBuild']]
    elif 'managerRelease' in report:
        lines += ['Manager source: '+report['managerRelease']]
    if 'device' in report: lines += [f"Disposable AVD API {report['device']['api']}; advertised ABIs: {report['device']['abis']}"]
    if report.get('pairing'): lines += ['Pairing: '+report['pairing']]
    for row in report['conditions']:
        lines += ['', row['condition']+' — '+row['stack'], f"Foreground package at sample times: {[(f['sec'], f['foreground']) for f in row['frames']]}",
                  '1989 receipt: '+row.get('receipt','not collected')]
    if 'interruption' in report: lines += ['', 'Observation stopped: '+report['interruption']]
    lines += ['', 'Visual verdict: pending review of actual game frames. Do not count a splash screen, blank frame or launch receipt as a menu change.']
    (out/'compatibility.txt').write_text('\n'.join(lines)+'\n')


def prepare(inputs, out):
    out.mkdir(parents=True, exist_ok=True)
    version, app, app_hash = manager_release()
    for name, digest in [(app,app_hash),(MOD,MOD_HASH),(OFFICIAL_FILE,GAME_HASH)]:
        if sha256(inputs/name)!=digest: raise ValueError('Release checksum mismatch: '+name)
    if (inputs/OFFICIAL_FILE).stat().st_size != LISTED_BYTES: raise ValueError('Wrong game file size')
    tools=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0'
    def apk(name): return inspect(tools/'aapt',tools/'apksigner',inputs/name)
    game, manager = apk(OFFICIAL_FILE), apk(app)
    year, edition = map(int, version.split('.'))
    if (manager['package'], manager['versionName'], manager['versionCode']) != (MANAGER, version, year*1000 + edition):
        raise ValueError('Signed manager does not match the pinned edition')
    if game['package'] != 'com.OmegaMegaGigalIntel.GrannyLegacy' or game['versionName'] != '1.3.3':
        raise ValueError('Not the stock Mobile 1.3.3 installation')
    report=dict(game=game, manager=manager, modSha256=MOD_HASH, listing=GAME_PAGE,
                source='https://github.com/bufferclick/1989/releases/tag/v1.3.3', conditions=[])
    pin = json.loads((HERE / 'stock-manager.json').read_text())
    if 'candidateRun' in pin:
        report['managerBuild'] = f"https://github.com/bufferclick/1989/actions/runs/{int(pin['candidateRun'])}"
        report['managerChannel'] = 'tested candidate (not a stable release)'
    else:
        report['managerRelease'] = f'https://github.com/bufferclick/1989/releases/tag/v{version}'
    log(report,out); print((out/'compatibility.txt').read_text())
    min_sdk=int(game['minSdk'] or 1)
    # Match the manager's verified Android Files environment; verify actual ARM ABI
    # translation/install on the image instead of assuming the host CPU equals the APK ABI.
    api=next((x for x in (34,35) if x>=min_sdk),None)
    if api is None: raise ValueError('The APK requires a newer Android API than the test images')
    if 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'],'a') as f: print(f'api={api}',file=f)


def shell(*args): return ui.adb('shell',*args,timeout=25).decode(errors='replace').strip()


def foreground():
    # Never mistake an old process in the background for a displayed game.
    info=shell('dumpsys','window','windows')
    match=re.search(r'mCurrentFocus=Window\{[^\n}]*? ([\w.]+)/',info)
    if not match: match=re.search(r'(?:topResumedActivity|mResumedActivity)[^\n}]*? ([\w.]+)/',shell('dumpsys','activity','activities'))
    return match[1] if match else None


def screenshot(out, name):
    data=ui.adb('exec-out','screencap','-p',timeout=12)
    if not data.startswith(b'\x89PNG\r\n\x1a\n') or min(struct.unpack('>II',data[16:24]))<240:
        raise ValueError('Screen capture was not a device PNG')
    (out/name).write_bytes(data)


def await_app(test, name, resume):
    # A slow first-boot Pixel Launcher may briefly block the screen during package indexing or a
    # density change. Choose Wait for that launcher only, at most once. Never dismiss warnings,
    # game/manager ANRs, install prompts, or consent screens. All captures still require a foreground app.
    end=time.monotonic()+55; waited=False; dump_retried=False; nodes=[]
    while time.monotonic()<end:
        try:nodes=ui.tree()
        except subprocess.CalledProcessError as err:
            # First-boot uiautomator itself was killed before a stock APK was
            # installed. Read the Home tree once more; never act on stale nodes
            # or handle a failed dump from an installer/game/manager this way.
            if name!='Android Home' or dump_retried or err.returncode!=137 or list(err.cmd[:4])!=['adb','shell','uiautomator','dump']:raise
            dump_retried=True;time.sleep(.8);continue
        if any(test(n) for n in nodes):return
        is_launcher_dialog=any(n.get('package')=='android' and n.get('text','').replace('’',"'")=="Pixel Launcher isn't responding" for n in nodes)
        wait_button=ui.find(nodes,'Wait','android')
        if is_launcher_dialog and not waited and wait_button is not None:
            ui.touch(wait_button); waited=True;print('First-boot Pixel Launcher: selected Wait before recording.',flush=True);resume()
    raise RuntimeError(f'{name} not in foreground: {ui.labels(nodes)}')


def open_manager():
    def start():shell('am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000','-n',MANAGER+'/.Desk')
    start();await_app(lambda n:n.get('package')==MANAGER and 'Library tab' in (n.get('content-desc'),n.get('text')), 'Manager Library',start)


def ready_home():
    def home():shell('am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.HOME')
    home();await_app(lambda n:'launcher' in n.get('package','').lower(),'Android Home',home)


def android_file(path):
    remote='/sdcard/Download/'+path.name
    ui.adb('push',str(path),remote,timeout=150)
    shell('am','broadcast','-a','android.intent.action.MEDIA_SCANNER_SCAN_FILE','-d','file://'+remote)


def index_file(name):
    # Some DocumentsUI versions keep the picker open with an explicit OPEN/SELECT action
    # (especially EXTRA_ALLOW_MULTIPLE). Click the actual row, then its confirmation if shown.
    clicked = False; presses = 0
    for attempt in range(14):
        nodes=ui.tree(); files=[n for n in nodes if ui.in_pkg(n,'files')]
        if not files:
            if clicked and any(ui.in_pkg(n,MANAGER) for n in nodes):return
            time.sleep(.4);continue
        if not clicked:
            list_mode = next((n for n in files if n.get('content-desc')=='List view' and n.get('enabled')=='true'),None)
            if list_mode is not None:ui.touch(list_mode);continue
        if clicked:
            choices=[n for n in files if n.get('enabled')=='true' and
                     (n.get('resource-id','').rsplit('/',1)[-1] in ('action_menu_select','button_select') or
                      (n.get('text','') or n.get('content-desc','')).strip().lower() in ('open','select','done'))]
            if choices:ui.touch(choices[-1]);time.sleep(.5);continue
        target=ui.find(files,name,'files')
        if target is not None:
            # Tap the row itself, not the caption/preview thumbnail in DocumentsUI's grid.
            # A real long-press followed by Open also works on multi-selection-only layouts.
            root=ET.fromstring(ui.adb('shell','cat','/data/local/tmp/1989-window.xml')); parents={c:p for p in root.iter() for c in p}
            caption=next((n for n in root.iter('node') if ui.in_pkg(n,'files') and n.get('text')==name),None)
            if caption is None:continue
            hit=caption
            while hit in parents and not(hit.get('clickable')=='true' or hit.get('resource-id','').endswith('/item_root')):
                hit=parents[hit]
            if not hit.get('bounds'):hit=caption
            x,y,xx,yy=map(int,re.findall(r'-?\d+',hit.get('bounds')));x,y=str((x+xx)//2),str((y+yy)//2)
            if presses==0:shell('input','tap',x,y)
            else:shell('input','swipe',x,y,x,y,'900')
            clicked=True;presses+=1;time.sleep(.65);continue
        folder=ui.find(files,'Downloads','files')
        if folder is None: folder=next((n for n in files if n.get('content-desc') in ('Show roots','Open navigation drawer','Show locations')),None)
        if folder is not None: ui.touch(folder)
    desc=[(n.get('text') or n.get('content-desc'),n.get('resource-id','').rsplit('/',1)[-1]) for n in files if n.get('text') or n.get('content-desc')]
    raise RuntimeError(f'Picker did not return {name}: {desc[-14:]}')


def pair_and_import(inputs, pkg):
    open_manager(); ui.tap('Setup tab')
    if ui.find(ui.tree(),'Confirm game',MANAGER) is not None:
        ui.tap('Confirm game');ui.tap(pkg); method='Installed launcher; package confirmed'
    else:
        android_file(inputs/OFFICIAL_FILE);ui.tap('Identify from APK');index_file(OFFICIAL_FILE);method='Original APK matched to installed signer'
    ui.tap('Pair');ui.wait('Library tab');android_file(inputs/MOD);ui.tap('import .roto(s)');index_file(MOD);ui.wait(TITLE)
    return method


def reveal(label):
    # The updater status takes an extra row above the scrollable Library on smaller displays.
    # Bring the real button, support text or receipt into view instead of assuming one viewport height.
    for _ in range(5):
        nodes=ui.tree(); item=ui.find(nodes,label,MANAGER)
        if item is not None:return item
        area=next((n for n in nodes if ui.in_pkg(n,MANAGER) and n.get('scrollable')=='true'),None)
        if area is None:break
        left,top,right,bottom=map(int,re.findall(r'-?\d+',area.get('bounds')))
        x=str((left+right)//2);dy=(bottom-top)//4
        shell('input','swipe',x,str(bottom-dy),x,str(top+dy),'320')
    return ui.wait(label)


def checked_control(on):
    desired=f'Buffer · v1.0 · {"Enabled" if on else "Disabled"}'
    if ui.find(ui.tree(),desired,MANAGER) is None:
        ui.tap('Manage overlay, '+TITLE);ui.tap('Enable' if on else 'Disable')
    ui.wait(desired);ui.wait('1 file');return desired


@contextlib.contextmanager
def record(out,prefix):
    remote='/sdcard/1989-'+prefix+'.mp4'
    proc=subprocess.Popen(['adb','shell','screenrecord','--bit-rate','1000000','--time-limit','155',remote],stdout=subprocess.DEVNULL)
    try: yield
    finally:
        if proc.poll() is None:
            running=subprocess.run(['adb','shell','pidof','screenrecord'],capture_output=True,timeout=10).stdout.split()
            for pid in running:
                if pid.isdigit():shell('kill','-2',pid.decode())
            try:proc.wait(timeout=15)
            except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=6)
        pulled=subprocess.run(['adb','pull',remote,str(out/(prefix+'.mp4'))],capture_output=True,timeout=45)
        if pulled.returncode==0:shell('rm','-f',remote)


def inspect_subtitle_slot(on, receipt):
    """Read only the public-facing report in the paired manager. No queries to the game or private storage."""
    ui.tap('Setup tab')
    for _ in range(6):
        nodes = ui.tree()
        target = ui.find(nodes, 'Inspect paired installation', MANAGER)
        if target is not None:
            ui.touch(target)
            break
        area = next((n for n in nodes if ui.in_pkg(n, MANAGER) and n.get('scrollable') == 'true'), None)
        if area is None: raise RuntimeError('No scrollable Setup page')
        left, top, right, bottom = map(int, re.findall(r'-?\d+', area.get('bounds')))
        x = str((left + right)//2); quarter = (bottom - top)//4
        shell('input', 'swipe', x, str(bottom-quarter), x, str(top+quarter), '350')
    else: raise RuntimeError('Paired installation report not reachable in Setup')
    ui.wait('Cancel')
    texts = [n.get('text', '') for n in ui.tree() if ui.in_pkg(n, MANAGER)]
    expected = ['Subtitle consumer in inspected manifest: No supported ROTO API declaration.',
                'Winning overlay/menu/subtitle.txt in 1989: ' + ('buffer.legacy-granny' if on else 'none'),
                'Last launch: ' + receipt]
    report = next((text for text in texts if all(line in ' '.join(text.split()) for line in expected)), None)
    if report is None:
        raise RuntimeError('Paired installation report did not match the controlled stack and receipt')
    ui.tap('Cancel'); ui.tap('Library tab')
    return report  # Actual TextView from the report dialog, not a reconstruction from the expected values.


def run(inputs,out):
    report=json.loads((out/'session.json').read_text()); pkg=report['game']['package']
    try:
        if shell('getprop','ro.kernel.qemu')!='1':raise RuntimeError('Only run unattended on a disposable emulator')
        report['device']=dict(api=shell('getprop','ro.build.version.sdk'),abis=shell('getprop','ro.product.cpu.abilist'))
        log(report,out)
        installed=set(shell('pm','list','packages').splitlines());
        if any('package:'+p in installed for p in (pkg,MANAGER,ui.FIXTURE)):raise ValueError('Not a clean standard/stock comparison')
        shell('wm','size','720x1440');shell('wm','density','288');shell('input','keyevent','KEYCODE_WAKEUP');shell('wm','dismiss-keyguard')
        # Suppress only Android's first-time navigation tutorial. No changes to either APK, its data, permissions or any account checks.
        shell('settings','put','secure','immersive_mode_confirmations','confirmed');shell('mkdir','-p','/sdcard/Download')
        shell('svc','power','stayon','true');shell('settings','put','system','screen_off_timeout','600000')
        ready_home()
        _, app, _ = manager_release()
        for name in (OFFICIAL_FILE,app):
            r=subprocess.run(['adb','install',str(inputs/name)],capture_output=True,text=True,timeout=180)
            if r.returncode or 'Success' not in r.stdout: raise RuntimeError('Install failed for '+name+': '+(r.stdout+r.stderr)[-420:])
        report['pairing']=pair_and_import(inputs,pkg);log(report,out)
        for prefix,on in [('01-control',False),('02-enabled',True),('03-disabled',False)]:
            shell('am','force-stop',pkg);open_manager();ui.tap('Library tab')
            row=dict(condition=prefix,stack=checked_control(on),frames=[]);report['conditions'].append(row);log(report,out)
            reveal('No ROTO support. Files stay in 1989.'); screenshot(out,prefix+'-library.png')
            row['launchButton'] = 'Open game'
            ui.touch(reveal(row['launchButton'])); start=time.monotonic()
            # Wait for the launch transition. Record in the game's orientation, not the manager's portrait canvas.
            for _ in range(16):
                if foreground()==pkg:break
                time.sleep(.5)
            time.sleep(2)
            with record(out,prefix):
                for sec in [8,30,65,108]:
                    time.sleep(max(0,start+sec-time.monotonic()));fg=foreground();name=f'{prefix}-{sec:03}.png';sample=dict(sec=round(time.monotonic()-start,1),foreground=fg)
                    if fg==pkg:
                        screenshot(out,name)
                        if foreground()==pkg:sample.update(image=name, sha256=sha256(out/name))
                        else:(out/name).unlink()
                    row['frames'].append(sample);log(report,out)
            if not row['frames'][-1].get('image'):
                raise RuntimeError('Stock game not in foreground at final capture; visual result inconclusive.')
            open_manager(); ui.tap('Library tab')
            expected = ('Launch requested. The game has not declared ROTO support; no mod application confirmed.'
                        if on else 'Launch requested with no enabled mods.')
            row['receipt'] = reveal(expected).get('text')
            screenshot(out,prefix+'-receipt.png'); log(report,out)
            row['pairedInspection'] = inspect_subtitle_slot(on, expected)
            log(report,out)
        print((out/'compatibility.txt').read_text())
    except Exception as e:
        report['interruption']=str(e)[:1800].replace('\n',' ')
        # Only capture expected first-party UI / system file picker on this clean emulator.
        try:
            at=foreground()
            if at in (MANAGER,pkg) or (at and at.endswith('.documentsui')):screenshot(out,'interrupted-screen.png')
        finally:log(report,out)
        raise


if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__);cmd.add_argument('mode',choices=['prepare','observe']);cmd.add_argument('inputs',type=Path);cmd.add_argument('out',type=Path)
    a=cmd.parse_args();(prepare if a.mode=='prepare' else run)(a.inputs,a.out)
