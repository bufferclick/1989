"""Diagnose supported, user-accessible file/launch paths. No patching, private data or synthetic game menu."""
import argparse
import json
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from stock_info import MANAGER, OFFICIAL_FILE, inspect, sha256
from released_menu import MOD, TITLE, android_file, checked_control, foreground, index_file, open_manager, screenshot, shell, ui


def triage(inputs, out):
    out.mkdir(parents=True, exist_ok=True)
    checks = {}
    def record(name, value):
        checks[name] = value; (out/'observations.json').write_text(json.dumps(checks,indent=2)+'\n')
    old = json.loads(Path('1989/art/stock-paired-library.json').read_text())
    game, app = inputs/OFFICIAL_FILE, inputs/f"1989.{old['manager']['versionName']}.apk"
    tools = Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0'
    for file, key in [(game,'game'), (app,'manager')]:
        info = inspect(tools/'aapt', tools/'apksigner', file)
        if info != old[key]: raise ValueError('Input differs from prior verified '+key)
        record(key,info)
    pkg = old['game']['package']; assert shell('getprop','ro.kernel.qemu')=='1'
    assert all('package:'+p not in shell('pm','list','packages').splitlines() for p in (pkg,MANAGER,ui.FIXTURE))
    rebuilt=inputs/'recompiled.roto'; subprocess.run([sys.executable,'1989roto/tools/compiler.py','1989roto/mods-src/legacy-granny',rebuilt],check=True)
    with zipfile.ZipFile(rebuilt) as z, zipfile.ZipFile(inputs/MOD) as release:
        assert sorted(z.namelist())==sorted(release.namelist())==['manifest.json','overlay/menu/subtitle.txt']; assert all(z.read(n)==release.read(n) for n in z.namelist());assert z.read('overlay/menu/subtitle.txt').decode()==TITLE
    record('recompiledPackage',{'sameContent':True,'release':sha256(inputs/MOD),'rebuilt':sha256(rebuilt)})
    manifest=subprocess.check_output([tools/'aapt','dump','xmltree',game,'AndroidManifest.xml'],text=True)
    record('declaredDocumentsProvider','"android.content.action.DOCUMENTS_PROVIDER"' in manifest)
    shell('svc','power','stayon','true');shell('settings','put','system','screen_off_timeout','600000');shell('wm','size','720x1440');shell('wm','density','288');shell('input','keyevent','KEYCODE_WAKEUP');shell('wm','dismiss-keyguard');shell('settings','put','secure','immersive_mode_confirmations','confirmed');shell('mkdir','-p','/sdcard/Download')
    for f in (game,app): assert b'Success' in ui.adb('install',str(f),timeout=180)
    record('advertisedDeviceAbis',shell('getprop','ro.product.cpu.abilist'))
    # Query Android's public chooser, without sending the document or calling an unadvertised component.
    for action in ('VIEW','SEND','SEND_MULTIPLE'):
        types = {}; extra=['-d','content://com.android.externalstorage.documents/document/primary%3ADownload%2FLegacy-Granny.roto'] if action=='VIEW' else []
        for mime in ('application/octet-stream','application/zip'):
            reply=shell('cmd','package','query-activities','--components','--user','0','-a','android.intent.action.'+action,*extra,'-t',mime,'-p',pkg)
            if 'Error' in reply or 'Unknown' in reply: raise RuntimeError('Resolver error: '+reply[:200])
            types[mime]=reply
        record('Android chooser '+action,types)
    open_manager();ui.tap('Setup tab');android_file(game);ui.tap('Identify from APK');index_file(OFFICIAL_FILE);ui.tap('Pair');ui.wait('Open game');record('pairing','Selected original APK in Android Files, matched installed package and signer')
    # Use the independently rebuilt data package, not a sideloaded fixture or edited app files.
    android_file(rebuilt);ui.tap('import .roto(s)');index_file(rebuilt.name);ui.wait(TITLE);record('oneFile',checked_control(True))
    shell('am','force-stop',MANAGER);open_manager();ui.wait(TITLE);ui.wait('1 file');ui.wait('No ROTO support. Files stay in 1989.');record('persistedAfterRestart',checked_control(True))
    def sample(name):
        # Sample the real game after the same fixed startup interval. Human reviews visible frames.
        frames=[]; start=time.monotonic()
        for sec in (8, 35, 75):
            time.sleep(max(0,start+sec-time.monotonic()));fg=foreground();frames.append({'sec':sec,'foreground':fg});record(name,{'samples':frames})
        if fg==pkg:
            screenshot(out,name+'.png')
            if foreground()==pkg:record(name,{'samples':frames,'sha256':sha256(out/(name+'.png'))})
            else:(out/(name+'.png')).unlink()
        # Not reaching a foreground menu is an inconclusive launch, not success or failure of the subtitle.
    record('directLaunchRequest',shell('am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000','-n',pkg+'/'+old['game']['launcher']))
    sample('direct-launch')
    shell('am','force-stop',pkg);open_manager();ui.tap('Open game');sample('manager-launch')
    open_manager();msg='Launch requested. The game has not declared ROTO support; no mod application confirmed.';ui.wait(msg);record('receipt',msg)
    print('Completed. Compare real direct/manager frames; this script does not infer a subtitle from a launch or screenshot hash.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('inputs',type=Path);ap.add_argument('output',type=Path);args=ap.parse_args()
    try: triage(args.inputs,args.output)
    except Exception as e:
        print('::error title=Stock triage stopped::'+str(e)[:1800].replace('\n',' '));raise
