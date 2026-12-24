"""Install the actual previous stable player, import old packs through Files, then let
Android replace it with the exact reviewed APK. No login, network feed, private-file
reads, reinstall, data clear or fixture APK. Run only on the disposable release AVD.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'1989/apk-check/ci'),str(ROOT/'1989roto/tools')]
import device as ui
from catalogue import legacy_key
from upgrade_pair import edition_code, pair

PKG = 'app.buffer.n1989.player'
ui.PKG = PKG
TMP = Path(os.environ['RUNNER_TEMP'])
RESULTS = ROOT/'1989/checks/results/mod-studio'

def verified(path, edition):
    m=json.loads((RESULTS/f'v{edition}'/'record.json').read_text())['manager']
    assert (m['package'],m['versionName'],m['versionCode'])==(PKG,edition,edition_code(edition)) and path.stat().st_size==m['bytes']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==m['sha256']
    return m

def launch(version,code):
    ui.shell('am','start','-W','-n',PKG+'/app.buffer.n1989.studio.ModStudio')
    ui.own(version)
    assert re.search(rb'\bversionCode='+str(code).encode()+rb'\b',ui.shell('dumpsys','package',PKG))

def check():
    old=TMP/'previous-stable/1989.apk';new=TMP/'reviewed-player.apk'
    older,newer=pair()
    previous=verified(old,older);candidate=verified(new,newer)
    assert previous['signerSha256']==candidate['signerSha256'] and len(previous['signerSha256'])==1
    assert not ui.shell('pm','list','packages',PKG).strip(), 'Expected an empty emulator'
    ui.shell('svc','wifi','disable');ui.shell('svc','data','disable')
    ui.shell('wm','size','840x1680');ui.shell('wm','density','240')
    assert b'Success' in ui.adb('install',old);launch(older,edition_code(older))
    files=[ROOT/'1989/mods/Legacy-Granny.roto',ROOT/'1989/mods/Fast-Intro.roto',ROOT/f'1989/mod-studio/ci/fixtures/Performance-Stats-{older}.roto']
    prior_hashes=json.loads((RESULTS/f'v{older}/record.json').read_text())['sha256']
    for file,member in zip(files,('Legacy-Granny.roto','Fast-Intro.roto','Performance-Stats.roto')):
        assert hashlib.sha256(file.read_bytes()).hexdigest()==prior_hashes[member]
    ids=[]
    for i,f in enumerate(files,1):
        with zipfile.ZipFile(f) as z:
            m=json.loads(z.read('manifest.json'))
            family=z.comment.decode().removeprefix('1989.bundle/1:') if z.comment else 'legacy-'+legacy_key(m)
            ids.append((m['id'],m['version'],family))
        ui.push(f,f.name);ui.tap(ui.control('Add mod'));ui.tap(ui.control('Choose .roto files'));ui.file_row(f.name)
        ui.own('1 mod loaded' if i==1 else f'{i} mods loaded')
    ui.tap(ui.control('Fast Intro mod, In use'));ui.tap(ui.control('Turn off'))
    want=['Performance Stats, In use','Fast Intro mod, Off','Legacy: Granny, In use']
    def check_order():
        ui.control(want[0],down=False)
        assert [ui.label(n) for n in ui.tree() if n.get('package')==PKG and ui.label(n) in want]==want
    check_order();ui.shell('input','keyevent','KEYCODE_HOME')
    assert b'Success' in ui.adb('install','-r',new);launch(newer,edition_code(newer));ui.own('3 mods loaded');check_order()
    for label,(mod,version,fingerprint) in zip(want,reversed(ids)):
        ui.tap(ui.control(label));ui.tap(ui.control('Mod details'))
        ui.wait(lambda n:n.get('package')==PKG and f'Mod ID: {mod} · v{version}' in ui.label(n) and 'Bundle ID: '+fingerprint in ui.label(n));ui.tap(ui.control('OK'))
    check_order();print('::notice title=Stable library upgrade::'+json.dumps({'old':previous['sha256'],'new':candidate['sha256'],'ordered':want,'from':older,'to':newer,'retainedFamilies':ids,'scope':'Exact stable APKs. Android install -r with no data clear; Files imports, order, switches, versions and family IDs read back offline. Not the public OTA test.'}),flush=True)

if __name__=='__main__':check()
