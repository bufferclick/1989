"""Test a real Files multi-selection and the real public update offer, on separate clean AVDs.
No staged game, injected catalogue or change to a user's device. Only read the library via its UI.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
import traceback
import zipfile

from release_mods import ROOT, spec
from upgrade_pair import CREDITS_NAME, CREDITS_FAMILY, credits_input, edition_code
sys.path.insert(0,str(ROOT/'1989/apk-check/ci'))
import device as ui

PKG=ui.PKG='app.buffer.n1989.player';HOME=PKG+'/app.buffer.n1989.studio.ModStudio'
D=Path(os.environ['RUNNER_TEMP'])/'mod-batch';OUT=D/'proof';OLD=ROOT/'1989/mod-studio/ci/fixtures/public-26.17'/CREDITS_NAME

def photo(name):
    b=ui.adb('exec-out','screencap','-p');assert b.startswith(b'\x89PNG\r\n\x1a\n');(OUT/name).write_bytes(b)

def open_files():
    ui.tap(ui.control('Add mod',down=False));ui.tap(ui.control('Choose .roto files'))

def in_files(test):return ui.wait(lambda n:ui.files(n) and n.get('enabled')=='true' and test(n))

def select_together(names):
    # A dedicated Downloads subdirectory avoids stale/identically named Recents files.
    folder='1989-published-mods';ui.shell('mkdir','-p','/sdcard/Download/'+folder)
    for n in names:ui.push(D/n,folder+'/'+n)
    open_files()
    in_files(lambda n:True)
    # Do not mistake a breadcrumb for a directory row on the second selection.
    def title(text):return lambda n:n.get('text')==text and n.get('resource-id','').endswith('/title')
    inside=any(ui.files(n) and title(names[0])(n) for n in ui.tree()) and any(ui.files(n) and n.get('text')==folder and not title(folder)(n) for n in ui.tree())
    if not inside and not any(ui.files(n) and title(folder)(n) for n in ui.tree()):
        ui.tap(in_files(lambda n:ui.label(n) in ('Show roots','Open navigation drawer','Show locations')))
        ui.tap(in_files(lambda n:n.get('text')=='Downloads' and n.get('resource-id','').endswith('/title')))
    if not inside:ui.tap(in_files(title(folder)))
    in_files(title(names[0]))
    grid=next((n for n in ui.tree() if ui.files(n) and ui.label(n)=='List view'),None)
    if grid is not None:ui.tap(grid)
    item=lambda name:in_files(lambda n:n.get('text')==name)
    if len(names)==1:ui.file_row(names[0]);return
    x,y,r,b=map(int,re.findall(r'-?\d+',item(names[0]).get('bounds')));cx=(x+r)//2;cy=(y+b)//2
    ui.shell('input','swipe',cx,cy,cx,cy,850)
    for n in names[1:]:ui.tap(item(n))
    ui.tap(in_files(lambda n:ui.label(n).lower() in ('open','select','done') or n.get('resource-id','').split('/')[-1] in ('action_menu_select','button_select')))

def details(title,creator,state,row):
    label=f'{title}, By {creator}, {state}';ui.control('Add mod',down=False);ui.tap(ui.control(label));ui.tap(ui.control('Mod details'))
    node=ui.wait(lambda n:n.get('package')==PKG and 'Mod ID: ' in ui.label(n));text=ui.label(node)
    match=re.search(r'Mod ID: ([^ ]+) · v([^\n]+)\nBundle ID: ([^\n]+)',text);assert match,text
    actual=[match[1],match[3],match[2]];assert actual==[row['id'],row['bundleId'],row['version']],actual
    ui.tap(ui.control('OK'));return actual

def closes_download_list(n):
    # Android's AlertDialog can capitalize its negative button as CLOSE.
    return (n.get('package')==PKG and n.get('enabled')=='true' and
            n.get('resource-id','').rsplit('/',1)[-1]=='button2' and ui.label(n).casefold()=='close')

def go_home():
    ui.shell('am','force-stop',PKG);ui.shell('am','start','-W','-n',HOME)

def run(mode):
    assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted' and ui.shell('getprop','ro.kernel.qemu').strip()==b'1'
    sel=json.loads((D/'selection.json').read_bytes());cfg=spec();names=list(cfg['packs']);rows=sel['rows'];OUT.mkdir(exist_ok=True)
    assert not ui.shell('pm','list','packages',PKG).strip() and hashlib.sha256((D/'1989.apk').read_bytes()).hexdigest()==sel['apk']
    assert b'Success' in ui.adb('install',D/'1989.apk');assert re.search(rb'\bversionCode='+str(edition_code(sel['player'])).encode()+rb'\b',ui.shell('dumpsys','package',PKG))
    # Import the issued 1.0 offline. No auto-offer, prior permission or cleared app data is assumed.
    for network in ('wifi','data'):ui.shell('svc',network,'disable')
    ui.shell('wm','size','840x1680');ui.shell('wm','density','240');go_home();ui.own(sel['player']);ui.own('0 mods loaded')
    has_credits=CREDITS_NAME in names
    better='Better-Controls.roto';upgrades=better in names and edition_code(sel['player'])>=26023
    if upgrades:
        f=ROOT/'1989/mod-studio/ci/fixtures/public-26.22'/better;assert hashlib.sha256(f.read_bytes()).hexdigest()=='cd1d68e378d250ae8b3362ee564aa5da0d66228b8ddea65988a94ee4d6a7a7e0'
        ui.push(f,'Issued-Controls.roto');open_files();ui.file_row('Issued-Controls.roto');ui.own('1 mod loaded');ui.tap(ui.control('Better Controls, By bufferclick, In use'));ui.tap(ui.control('Turn off'))
    def confirms():
        ui.own('Update this mod?');ui.wait(lambda n:n.get('package')==PKG and 'Better Controls: v1.0 → v1.1' in ui.label(n))
    def answer(yes):ui.tap(ui.wait(lambda n:n.get('package')==PKG and n.get('resource-id','').endswith('/button'+('1' if yes else '2')) and ui.label(n).casefold()==('update' if yes else 'cancel')))
    if has_credits:
        assert credits_input(OLD,issued=True)['version']=='1.0';ui.push(OLD,'Issued-Credits-1.0.roto');open_files();ui.file_row('Issued-Credits-1.0.roto');ui.own('1 mod loaded')
        ui.tap(ui.control('No Start Credits, By bufferclick, In use'));ui.tap(ui.control('Turn off'))
        details('No Start Credits','bufferclick','Off',dict(id='buffer.no-start-credits',bundleId=CREDITS_FAMILY,version='1.0'))
    new_names=[n for n in names if n!=CREDITS_NAME]
    if mode=='files':
        select_together(names)
        if upgrades:
            confirms();answer(False);ui.own('1 mod loaded');ui.own('Better Controls, By bufferclick, Off');select_together(names);confirms();answer(True)
        if upgrades or has_credits:ui.own('1 mod updated');ui.tap(ui.control('Dismiss'))
    else:
        for network in ('wifi','data'):ui.shell('svc',network,'enable')
        deadline = time.monotonic()+35
        while b'Active default network: none' in ui.shell('dumpsys','connectivity'):
            assert time.monotonic()<deadline, 'Android did not regain a default network'
            time.sleep(.4)
        go_home();ui.own(sel['player'])
        if edition_code(sel['player'])>=26020:
            # Use the shipping catalogue to download both *public* packs into an empty library.
            # No sideloaded fallback here: the previous job already covered the Files picker.
            if upgrades:
                offer='1 mod can be updated';ui.control(offer);ui.control('Better Controls, By bufferclick, Off, update available');photo('public-offer.png');ui.tap(ui.control(offer,down=False));confirms();answer(False);ui.control(offer);ui.tap(ui.control(offer,down=False));confirms();answer(True);ui.own('1 mod updated');ui.tap(ui.control('Dismiss'))
            for n,row in zip(names,rows,strict=True):
                if upgrades and n==better:continue
                title=Path(n).stem.replace('-',' ')
                ui.tap(ui.control('Add mod',down=False));ui.tap(ui.control('Published mods'))
                edit=ui.wait(lambda x:x.get('package')==PKG and x.get('class')=='android.widget.EditText')
                ui.tap(edit);ui.shell('input','text',title.split()[0]);
                if b'mInputShown=true' in ui.shell('dumpsys','input_method'):ui.shell('input','keyevent','KEYCODE_BACK')
                def control(label):return ui.wait(lambda x:x.get('package')==PKG and label in (x.get('text'),x.get('content-desc')),timeout=90)
                ui.tap(control('Details: '+title));control('Requires player '+row['requiresPlayer']+' or later');photo(n+'.png')
                ui.tap(control('Install: '+title));control(title+': Added to your library.');assert control('In library: '+title).get('enabled')=='false'
                ui.tap(control('Back to published mods'));ui.tap(control('Back'))
        else:
            if has_credits:
                # Enable neither the mod nor a manual catalogue override. The production app must discover 1.1 itself.
                ui.wait(lambda n:n.get('package')==PKG and ui.label(n)=='1 mod can be updated',timeout=100)
                ui.control('No Start Credits, By bufferclick, Off, update available');photo('public-offer.png')
                ui.tap(ui.control('1 mod can be updated',down=False));ui.own('1 mod updated');ui.tap(ui.control('Details'))
                new=rows[names.index(CREDITS_NAME)]['version'];ui.wait(lambda n:n.get('package')==PKG and f'No Start Credits: v1.0 → v{new}' in ui.label(n));ui.tap(ui.control('OK'));ui.tap(ui.control('Dismiss'))
            else:
                ui.tap(ui.control('More options'));ui.tap(ui.control('Check mod updates'))
                ui.wait(lambda n:n.get('package')==PKG and ui.label(n)=='No newer catalogue versions for your mods.',timeout=80)
            # Also find each actual compatible public download in Add mod, including packs not installed yet.
            ui.tap(ui.control('Add mod',down=False));ui.tap(ui.control('Download published mods'))
            for n,r in zip(names,rows,strict=True):ui.control(Path(n).stem.replace('-',' ')+' · v'+r['version'])
            photo('published-downloads.png');ui.tap(ui.wait(closes_download_list))
            new_names=[n for n in names if n!=CREDITS_NAME]
            if new_names:select_together(new_names)
    ui.own('1 mod loaded' if len(names)==1 else f'{len(names)} mods loaded')
    actual=[]
    for name,row in zip(names,rows,strict=True):
        assert hashlib.sha256((D/name).read_bytes()).hexdigest()==row['sha256']
        with zipfile.ZipFile(D/name) as z:m=json.loads(z.read('manifest.json'))
        actual.append(details(m['title'],m['creator'],'Off' if name==CREDITS_NAME or upgrades and name==better else 'In use',row))
    photo('imported-library.png');result=dict(mode=mode,selection=sel,observed=actual,retainedOff=has_credits or upgrades,reviewedBetter=upgrades,selectedTogether=len(names) if mode=='files' else 0 if edition_code(sel['player'])>=26020 else len(new_names))
    (OUT/'imports.json').write_text(json.dumps(result,indent=2)+'\n');print('::notice title=Verified mod imports '+mode+'::'+json.dumps(result,separators=(',',':')),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('files','live'));args=p.parse_args()
    try:run(args.mode)
    except Exception:
        OUT.mkdir(exist_ok=True);photo('last-screen.png');print('::error title=Mod library check::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-1600:],flush=True);raise
