"""Round-trip a user-selected document through Android Files and the game's own UI.
The separate coverage run instruments a disposable build; the playable test fixture never does.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import sys
import traceback
import time
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'1989/mod-studio/ci'))
import device_studio as r
from game_settings import visual
from local_game import award,shop,enter_hud,position,sensitivity,_stick,move_stock_stick

GROUPS=('integers','decimals','switches','text')


def doc_button(name):
    r.more('Global settings file')
    r.ui.tap(r.ui.wait(lambda n:n.get('package')==r.M and r.ui.label(n).casefold()==name.casefold()))


def export(*,custom=False,name='global.settings'):
    # Only the disposable fixture's Downloads directory. Never confirm an
    # overwrite, or read an older same-name document as the result of this export.
    assert re.fullmatch(r'[a-z][a-z0-9-]*[.]settings',name)
    assert name not in r.shell('ls','-1','/sdcard/Download').splitlines(), name
    doc_button('Export')
    r.ui.wait(lambda n:r.ui.files(n) and n.get('text')=='global.settings')
    in_downloads=any(r.ui.files(n) and (r.ui.label(n)=='Files in Downloads' or
        n.get('resource-id','').endswith('/breadcrumb_text') and n.get('text')=='Downloads') for n in r.ui.tree())
    if not in_downloads:
        r.ui.tap(r.ui.wait(lambda n:r.ui.files(n) and n.get('content-desc') in ('Show roots','Open navigation drawer','Show locations')))
        r.ui.tap(r.ui.wait(lambda n:r.ui.files(n) and n.get('text')=='Downloads' and n.get('resource-id','').endswith('/title')))
    if name != 'global.settings':
        field=lambda n:r.ui.files(n) and n.get('class')=='android.widget.EditText'
        r.ui.tap(r.ui.wait(lambda n:field(n) and n.get('text')=='global.settings'))
        r.shell('input','keycombination','KEYCODE_CTRL_LEFT','KEYCODE_A');r.shell('input','text',name)
        r.ui.wait(lambda n:field(n) and n.get('text')==name)
        if 'mInputShown=true' in r.shell('dumpsys','input_method'):r.shell('input','keyevent','KEYCODE_BACK')
    r.ui.tap(r.ui.wait(lambda n:r.ui.files(n) and r.ui.label(n).casefold()=='save' and n.get('enabled')=='true'))
    r.own('Saved global.settings.',how='prefix')
    dst=r.D/name
    r.adb('pull','/sdcard/Download/'+name,dst)
    text=dst.read_text(encoding='utf-8');assert '\n  "game"' in text
    doc=json.loads(text);assert set(doc)=={'format','game',*GROUPS}|({'betterControls'} if custom else set());assert doc['format']=='1989.global.settings/'+('2' if custom else '1')
    return doc


def select(doc,name):
    f=r.D/name
    f.write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8')
    r.ui.push(f,name);doc_button('Import');r.ui.file_row(name)


def installed_fixture():
    path=r.shell('pm','path',r.M).removeprefix('package:')
    assert path.startswith('/data/app/') and path.endswith('/base.apk') and '\n' not in path
    installed=r.D/'installed-manager.apk';r.adb('pull',path,installed)
    data=installed.read_bytes();assert data==r.MANAGER.read_bytes()
    with zipfile.ZipFile(installed) as z:
        assert b'RotoTestOptions' not in z.read('assets/frame-meter.bin'), 'Never distribute the coverage build'
    return hashlib.sha256(data).hexdigest()


def run(after_boot=False):
    assert r.M=='app.buffer.n1989.player.rehearsal'
    proofs={}
    if after_boot:
        # Reuse the same manager, game installation, signer and enabled Stats pack; no reinstall or data clear.
        assert (r.OUT/'boot-check.json').is_file()
        proofs['installedFixtureSha256']=installed_fixture()
        r.home();r.own('1 mod loaded')
        # The first half has already read the live meter. Stop its continuous text
        # updates before UIAutomator waits for the accessibility tree of the test wallet.
        r.click('Performance Stats, By bufferclick, In use');r.click('Turn off');r.own('Play installed game')
    else:
        r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home()
        from audit_settings_names import read_coverage

    def coverage(label,document):
        if after_boot:return   # Only the separate, instrumentation-enabled workflow audits the preference store.
        result=read_coverage(r.adb('logcat','-d','-v','raw','-s','RotoTestOptions:I','*:S'),document)
        print('::notice title=Observed game preference coverage::'+json.dumps(result),flush=True)
        # Day 1 initializes these stock gameplay-state names. They have not been
        # established as portable options; do not silently enlarge the import allowlist.
        observed=set(result['unmappedStockNumericNames']);nonportable={'GameTimer','LavaFrance','Teddied'}
        assert not observed-nonportable and not result['unmappedStockTextNames'], ('Unreviewed stock preferences',result)
        result['intentionallyNotPortable']=sorted(observed)
        proofs[label]=result

    from shop_probe import build
    pack=build(r.D);r.ui.push(pack,pack.name);r.add(pack.name)
    r.ui.tap(r.tap_sign(1,'Update') if after_boot else r.tap_sign(1,'Install'))
    r.opened_game(r.COPY);shop(r.COPY,'before',0);award(r.COPY);shop(r.COPY,'buy',1000,buy=True)
    # This is the *initial* slider/position setup, not a cold-read assertion.
    # Shop returned to the verified title: enter Options, edit FOV and continue
    # directly into gameplay rather than killing Unity twice between adjacent pages.
    initial=visual(r.COPY,'chosen',False,r.STATS_ACTIVITY,True,stay_in_game=True)
    intro=r.intro_tools();intro.tap(r.COPY,1280,657);ref,regions,play=intro.SPECS['tips'];intro.frame(r.COPY,'transfer-tips',ref,regions);time.sleep(1);intro.tap(r.COPY,*play)
    intro.frame(r.COPY,'transfer-entry',intro.HUD,intro.STICK);layout=position(r.COPY,intro)
    r.home();doc=export();coverage('firstCoverage',doc)
    assert doc['decimals']['goldCoins']==995 and any(doc[g].get('grandpaOptionPurchased') for g in GROUPS)
    fov,=[doc[g] for g in ('integers','decimals') if 'fieldOfViewDegrees' in doc[g]]
    assert fov['fieldOfViewDegrees']==85

    values={k:v for g in GROUPS for k,v in doc[g].items()};assert all(k in values for k in ('JoystickX','JoystickY','CustomizedJoystick','sensitivity'))
    assert 'sensitivity' in doc['decimals'] or 'sensitivity' in doc['integers']
    # Only this run's intentionally moved gamepad on the disposable emulator.
    # Pair the exported numbers with the actual centre; don't assume the game
    # stores normalized/top-left coordinates when routing standalone touches.
    stick_coordinates={k:values[k] for k in ('JoystickX','JoystickY','CustomizedJoystick')}
    print('::notice title=Stock stick coordinate witness::'+json.dumps(dict(exported=stick_coordinates,gameplay=layout['movedAt'],pixels=[1440,720])),flush=True)
    sensitivity_type=next(g for g in GROUPS if 'sensitivity' in doc[g]);initial_sensitivity=values['sensitivity']
    def cold_gameplay(label,stage,*,verify_handoff=False):
        # Both exports are followed by an ordinary cold launcher start. The
        # earlier one can stop before ANY import. Keep its own PID and one Play;
        # never ascribe that tap or screen to the later 937/slider readback.
        r.base.start(r.COPY,r.STATS_ACTIVITY)
        if not after_boot:return enter_hud(r.COPY,intro,label)
        sys.path[:0]=[str(ROOT/'1989/mod-studio/publish'),str(ROOT/'1989/spawn-build')]
        from focused_title import read as handoff
        pid=r.shell('pidof',r.COPY)
        try:
            frame=enter_hud(r.COPY,intro,label)
            if verify_handoff:proofs['postExportFirstPlay']=handoff(r,pid,native=True)
            return frame
        except (AssertionError,RuntimeError):
            from read_game_frame import handoff_state
            from title_observation import record
            handoff_state(r,pid,installer=False);record(r,r.COPY,stage,False)
            raise

    # Move the actual slider away, so simply ignoring the import cannot pass.
    cold_gameplay('transfer-other','first-export-gameplay');other=sensitivity(r.COPY,intro,'transfer-other-slider',True)
    _,other_stick=move_stock_stick(r.COPY,intro,'Low-Middle.roto','transfer-other-stick');r.home()
    bad=json.loads(json.dumps(doc));bad['integers']['NotAnOfflineOption']=1
    select(bad,'invalid.settings');r.own('Not a compatible global.settings',how='prefix')
    doc['decimals']['goldCoins']=937;fov['fieldOfViewDegrees']=65
    select(doc,'mine.settings');r.own('Imported global.settings.',how='prefix')
    r.base.start(r.COPY,r.STATS_ACTIVITY);shop(r.COPY,'imported',937,unlocked=True)
    restored=visual(r.COPY,'restored',False,r.STATS_ACTIVITY)
    assert initial['after']-restored['after']>65
    # Only move the test document this very run created in Downloads; prevent Files
    # auto-suffixing the second export. Never read private app files or clear game data.
    r.shell('mv','/sdcard/Download/global.settings','/sdcard/Download/first-export.settings')
    r.home();again=export();coverage('secondCoverage',again)
    mismatches={g:sorted(k for k in doc[g].keys()|again[g].keys() if doc[g].get(k)!=again[g].get(k)) for g in GROUPS}
    assert again==doc, ('Cold-launch re-export differed from the imported file',mismatches)
    # Export at the cold title before starting another randomized Day 1. The game
    # is allowed to choose a new item Preset when Play starts a new run. Do not
    # exempt Preset (or any other key) from the document equality check above.
    stick=_stick(cold_gameplay('transfer-restored','post-export-gameplay',verify_handoff=True))
    thumb=sensitivity(r.COPY,intro,'transfer-restored-slider')
    from math import dist
    assert dist(other_stick,stick)>120 and dist(stick,layout['movedAt'])<=6 and abs(layout['sensitivityChosen']-thumb)<=2 and abs(other-thumb)>60, (layout,other,thumb,stick)

    print('::notice title=Settings transfer in gameplay::'+json.dumps(dict(differentStick=other_stick,restoredStick=stick,differentThumb=other,importedThumb=thumb,fullColdExport=True)),flush=True)
    record={'scope':'Android Files and signed-out game UI on an isolated test fixture; only settings initialized on this device.',
            'exported':'global.settings','backupKeys':sorted(k for g in GROUPS for k in doc[g]),
            'balance':[995,937],'FOV':[85,65],'knobs':[initial['after'],restored['after']],
            'layout':layout,'exportedStick':stick_coordinates,'differentStick':other_stick,'restoredStick':stick,'sensitivity':{'group':sensitivity_type,'value':initial_sensitivity,'differentThumb':other,'importedThumb':thumb},
            'purchaseRetained':True,'unknownKeyRejected':True,'fullDocumentMatchedAfterColdLaunch':True,**proofs}
    record.update(edition=r.EDITION,source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']))
    print('::notice title=Portable global settings::'+json.dumps(record))
    (r.OUT/'settings-check.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--after-boot',action='store_true',help='Check the exact playable, non-instrumented fixture after its boot comparison')
    try:run(parser.parse_args().after_boot)
    except Exception:
        print('::error title=Settings file check::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-2600:],flush=True)
        r.screen('settings-failure.png')
        from read_settings_screen import read
        read(r.OUT/'settings-failure.png')
        raise
