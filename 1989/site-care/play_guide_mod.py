"""No special host: import the guide-only Practice example into the public 26.14 APK.
Read the actual local Shop and rendered frame meter, then disable/re-sign the same game.
"""
import hashlib, json, os, sys, traceback, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'1989/mod-studio/ci'))
import device_studio as r
from local_game import shop, title, enter_hud
from game_settings import meter


def run():
    pub=json.loads((ROOT/'1989/checks/results/mod-studio/v26.14/publication.json').read_bytes())['feed']
    player=r.identity(r.MANAGER);assert (player['package'],player['versionName'],player['sha256'],player['signerSha256'])==(pub['package'],pub['version'],pub['sha256'],[pub['signerSha256']])
    r.install_stock(r.APK);r.EDITION=pub['version'];assert r.M==pub['package']
    for mode in ('wifi','data'):r.shell('svc',mode,'disable')
    assert 'Success' in r.adb('install',r.MANAGER);r.home();r.own('0 mods loaded')
    f=Path(os.environ['RUNNER_TEMP'])/'Practice.roto';r.ui.push(f,f.name);r.add(f.name);r.own(r.count(1))
    pkg=r.COPY; r.ui.tap(r.tap_sign(1,'Install'));r.opened_game(pkg);on=r.identity(r.installed_copy(pkg))
    def game_node(s):return r.ui.wait(lambda n:n.get('package')==pkg and s in (n.get('text'),n.get('content-desc')))
    # Auto-open was checked above. Start the actual installed game as the reader
    # would on a subsequent cold launch, after pulling its installed identity.
    r.base.start(pkg,r.STATS_ACTIVITY)
    shop(pkg,'guide-before',0);handle=game_node('Mod menu');assert handle.get('text')=='Practice';r.ui.tap(handle)
    r.ui.tap(game_node('+25 gold'));r.ui.tap(game_node('Mod menu'));shop(pkg,'guide-after',25)
    intro=r.intro_tools();enter_hud(pkg,intro,'guide-hud');r.ui.tap(game_node('Mod menu'));r.ui.tap(game_node('Frame meter'))
    readings=meter(pkg,'guide-meter.png');r.home();r.click('Practice menu, In use');r.click('Turn off');r.own(r.count(0));r.ui.tap(r.tap_sign(0,'Update'));r.opened_game(pkg)
    installed=r.installed_copy(pkg);off=r.identity(installed);assert on['package']==off['package']==pkg and on['signerSha256']==off['signerSha256'] and on['sha256']!=off['sha256']
    with zipfile.ZipFile(installed) as z:assert b'menu=' in z.read('assets/1989-game.properties').splitlines()
    title(pkg);nodes=r.ui.tree();assert any(n.get('package')==pkg for n in nodes) and not any(n.get('content-desc')=='Mod menu' for n in nodes)
    shop(pkg,'guide-restored',25)
    proof=dict(player=player['sha256'],edition=player['versionName'],pack=hashlib.sha256(f.read_bytes()).hexdigest(),guide=hashlib.sha256((ROOT/'1989roto/Ai knowledge.readme').read_bytes()).hexdigest(),shop=[0,25,25],gameplaySamples=readings,removedMenu=True,gamePackage=pkg,signer=off['signerSha256'],run=int(os.environ['GITHUB_RUN_ID']))
    (r.OUT/'guide-check.json').write_text(json.dumps(proof,indent=2)+'\n');print('::notice title=Guide-only mod in public player::'+json.dumps(proof))


if __name__=='__main__':
    try:run()
    except Exception:
        frame=r.OUT/'last-frame.png'
        if frame.is_file():
            sys.path.insert(0,str(ROOT/'1989/mod-studio/publish'));from read_game_frame import summary
            summary(frame,r.base.REFS/'before-play.png')
        print('::error title=Guide-only Android check::'+' | '.join(traceback.format_exc(limit=8).splitlines())[-2200:]);raise
