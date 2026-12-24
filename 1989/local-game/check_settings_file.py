"""Exercise Android Files in the manager and import into the very same local game.
Read only the document the user explicitly exported, not either app's private data.
"""
from pathlib import Path
import json,sys,traceback
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'1989/mod-studio/ci'))
import device_studio as r
from game_settings import visual
from local_game import award,shop

def item(text):return r.ui.wait(lambda n:n.get('package')==r.M and r.ui.label(n).lower()==text.lower())
def doc_button(name):r.more('Global settings file');r.ui.tap(item(name))
def export():
    doc_button('Export');r.ui.wait(r.ui.files);r.ui.wait(lambda n:r.ui.files(n) and n.get('text')=='global.settings')
    if not any(r.ui.files(n) and (r.ui.label(n)=='Files in Downloads' or n.get('resource-id','').endswith('/breadcrumb_text') and n.get('text')=='Downloads') for n in r.ui.tree()):
        r.ui.tap(r.ui.wait(lambda n:r.ui.files(n) and n.get('content-desc') in ('Show roots','Open navigation drawer','Show locations')));r.ui.tap(r.ui.wait(lambda n:r.ui.files(n) and n.get('text')=='Downloads' and n.get('resource-id','').endswith('/title')))
    r.ui.tap(r.ui.wait(lambda n:r.ui.files(n) and r.ui.label(n).lower()=='save' and n.get('enabled')=='true'));r.own('Saved global.settings.')
    dst=r.D/'global.settings';r.adb('pull','/sdcard/Download/global.settings',dst);text=dst.read_text();assert '\n  "game"' in text;return json.loads(text)
def select(doc,name):
    f=r.D/name;f.write_text(json.dumps(doc,indent=2)+'\n');r.ui.push(f,name);doc_button('Import');r.ui.file_row(name)
def run():
    assert r.M.endswith('preview'+r.EDITION.replace('.',''));r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home();pack=r.OUT/'Pocket-Menu.roto';r.ui.push(pack,pack.name);r.add(pack.name)
    r.ui.tap(r.tap_sign(1,'Install'));r.opened_game(r.COPY);shop(r.COPY,'before',0);award(r.COPY);shop(r.COPY,'buy',1000,buy=True)
    initial=visual(r.COPY,'chosen',True,r.STATS_ACTIVITY,True);r.home();doc=export()
    from audit_settings_names import eligible
    identifiers=eligible(r.APK);names=set(r.adb('logcat','-d','-v','raw','-s','RotoTestOptions:I','*:S').split()) & identifiers
    print('::notice title=Unmapped offline setting names::'+json.dumps(sorted(names)),flush=True)
    assert set(doc)=={'format','game','integers','decimals','switches','text'}
    assert doc['decimals']['Coins']==995 and any(v.get('GRANDPA_BOUGHT') for v in (doc['integers'],doc['decimals'],doc['switches']));fov,=[v for v in (doc['integers'],doc['decimals']) if 'FOV' in v];preset=fov['FOV'];assert preset in (5,85),('Unexpected stored FOV for displayed 85 degrees',preset)
    bad=json.loads(json.dumps(doc));bad['integers']['NotAnOfflineOption']=1;select(bad,'invalid.settings');r.own('Not a compatible global.settings',how='prefix')
    doc['decimals']['Coins']=937;fov['FOV']=1 if preset==5 else 65;select(doc,'mine.settings');r.own('Imported global.settings.',how='prefix');r.base.start(r.COPY,r.STATS_ACTIVITY);shop(r.COPY,'imported',937,unlocked=True);restored=visual(r.COPY,'restored',True,r.STATS_ACTIVITY);assert initial['after']-restored['after']>65
    record={'scope':'Android Files and game UI on an isolated preview','exported':'global.settings','backupKeys':sorted(k for g in ('integers','decimals','switches','text') for k in doc[g]),'balance':[995,937],'FOV':[85,65],'storedFov':[preset,fov['FOV']],'knobs':[initial['after'],restored['after']],'purchaseRetained':True,'unknownKeyRejected':True};print('::notice title=Portable global settings::'+json.dumps(record));(r.OUT/'settings-check.json').write_text(json.dumps(record,indent=2)+'\n')
if __name__=='__main__':
    try:run()
    except Exception:
        print('::error title=Settings file check::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-2600:],flush=True);r.screen('settings-failure.png');raise
