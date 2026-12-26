"""Does *offering* the subtitle as an Android Files document change the exact stock title?
Not a surrogate reader: only stock Granny and the verified File Desk manager are installed.
"""
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys
import time
import traceback
from PIL import Image
from content_menus import PINS, REFS, TITLE, SIZE, capture, foreground, labels_match, sha256
from stock_surface import GAME, adb, cold, inspect, install_stock

BASE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('picker_ui',BASE.parent/'picker-lab/ci/device.py')
ui=importlib.util.module_from_spec(spec);spec.loader.exec_module(ui)

def sample(out,condition):
    refpath=REFS/TITLE;assert sha256(refpath)==PINS[TITLE];ref=Image.open(refpath).convert('L');assert ref.size==SIZE
    began=time.monotonic();cold();end=began+135
    while time.monotonic()<end:
        b=capture()
        if b and labels_match(b,ref):break
        time.sleep(3)
    else:raise ValueError('No verified foreground stock title for '+condition)
    first=time.monotonic();rows=[]
    for sec in (0,15):
        time.sleep(max(0,first+sec-time.monotonic()));b=capture();overlap=labels_match(b,ref) if b else None
        assert overlap and foreground()==GAME,'Lost foreground title; inconclusive'
        name=f'{condition}-{sec}s.png';(out/name).write_bytes(b);rows.append({'frame':name,'secondsAfterLaunch':round(time.monotonic()-began,2),'titleLabels':overlap,'foreground':GAME})
    return rows

def run(stock,batch,out):
    pin=json.loads((BASE/'file-desk-pin.json').read_text());rec=json.loads((batch/'device.json').read_text());assert (rec['source'],rec['run'])==(pin['source'],pin['run'])
    apk=batch/'1989-File-Desk.apk';pack=batch/'Lantern-Shift.roto'
    assert sha256(apk)==rec['sha256'][apk.name]==pin['managerSha256'] and sha256(pack)==rec['sha256'][pack.name]==sha256(BASE.parent/'picker-lab/Lantern-Shift.roto')
    t=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0';manager=inspect(t/'aapt',t/'apksigner',apk)
    assert (manager['package'],manager['versionName'],manager['signerSha256'])==(ui.M,'1.0',[rec['packages'][ui.M]['signer']])
    game=install_stock(stock);out.mkdir(parents=True,exist_ok=False)
    assert 'Success' in adb('install',str(apk),timeout=100);ui.push(pack,pack.name);ui.launch(ui.M)
    ui.pick(ui.M,'Import .roto','Downloads',pack.name);ui.tap(ui.own(ui.M,'Disable Lantern Shift'));ui.own(ui.M,'Nothing offered')
    rows=[{'state':'pack disabled; nothing offered','frames':sample(out,'01-off')}]
    ui.launch(ui.M);ui.tap(ui.own(ui.M,'Enable Lantern Shift'));ui.tap(ui.own(ui.M,'Offer subtitle.txt'));ui.own(ui.M,'Offered: subtitle.txt')
    def stat():
        n=ui.wait(lambda n:n.get('package')==ui.M and re.fullmatch(r'buffer\.lantern-shift · 14 bytes · \d+ read opens \(not proof of display\)',ui.label(n)));return int(re.search(r'(\d+) read opens',ui.label(n))[1])
    before=stat();shots=sample(out,'02-offered');ui.launch(ui.M);ui.own(ui.M,'Offered: subtitle.txt');after=stat();assert after>=before
    b=ui.adb('exec-out','screencap','-p');assert foreground()==ui.M and b.startswith(b'\x89PNG');(out/'file-desk-after.png').write_bytes(b)
    rows.append({'state':'pack enabled; winning subtitle.txt offered in Android Files','frames':shots,'offerReadOpensBefore':before,'offerReadOpensAfter':after})
    ui.tap(ui.own(ui.M,'Disable Lantern Shift'));ui.own(ui.M,'Nothing offered');rows.append({'state':'pack disabled again; offer retired','frames':sample(out,'03-off-again')})
    assert ('package:'+ui.R) not in adb('shell','pm','list','packages').splitlines()
    result=dict(run=int(os.environ['GITHUB_RUN_ID']),source=os.environ['GITHUB_SHA'],api=34,game=game,manager=manager,managerPin=pin,packSha256=sha256(pack),conditions=rows,
       scope='Fresh normal stock launches with no taps inside the game, no grant fabricated for the game, no Lantern Room. A read count is not a display verdict.',sha256={f.name:sha256(f) for f in sorted(out.glob('*.png'))})
    (out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    try:run(*map(Path,sys.argv[1:]))
    except Exception:
        print('::error title=Stock File Desk comparison::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-2500:].replace('%','%25'),flush=True);raise
