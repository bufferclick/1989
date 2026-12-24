"""Short, independent Android regression for the local Shop. Use the same manager, Files
picker, signing flow and real game as release CI; no private files or balances are seeded.
Builds the current checkout with an isolated preview identity; it can never publish a release.
"""
import json,math,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'1989/mod-studio/ci'))
import device_studio as runner
from local_game import award,shop,colours,enter_hud,position,default_position
from device_test import adb,ui

def run():
    info=runner.identity(runner.MANAGER)
    assert info['versionName']==runner.EDITION and info['package']==runner.M
    assert info['package']=='app.buffer.n1989.player.preview'+runner.EDITION.replace('.','') and len(info['signerSha256'])==1
    runner.install_stock(runner.APK);assert 'Success' in adb('install',runner.MANAGER);runner.home()
    for pack in ['Pocket-Menu','Double-Saturation']:
        f=ROOT/'1989/mods'/(pack+'.roto');ui.push(f,f.name);runner.add(f.name)
    def toggle(label,enabled):
        runner.click(label+', By bufferclick'+(', Off' if enabled else ', In use'));runner.click('Turn on' if enabled else 'Turn off')
    def sign(n,kind):ui.tap(runner.tap_sign(n,kind));runner.opened_game(runner.COPY)
    toggle('Double Saturation',False);sign(1,'Install');pkg=runner.COPY
    before=shop(pkg,'shop-off',0);moved=award(pkg);shop(pkg,'shop-awarded',1000,buy=True)
    print('::notice title=Actual Shop::'+json.dumps(dict(start=0,credit=1000,spent=5,after=995,handle=moved)),flush=True)
    intro=runner.intro_tools();enter_hud(pkg,intro,'layout-entry');layout=position(pkg,intro)
    runner.home();toggle('Double Saturation',True);sign(2,'Update');on=shop(pkg,'shop-saturated',995,unlocked=True)
    layout['afterSign']=default_position(pkg,intro)
    assert math.dist(layout['stockAt'],layout['afterSign'])<=6,('Not the stock stick after the next sign',layout)
    print('::notice title=Saved then reset control::'+json.dumps(layout),flush=True)
    runner.home();toggle('Double Saturation',False);toggle('Pocket Menu',False);sign(0,'Update');after=shop(pkg,'shop-restored',995,unlocked=True)
    color=colours(before,on,after);result={'player':info['sha256'],'balance':[0,1000,995,995,995],'handle':moved,'saturation':color,'controlPosition':layout}
    print('::notice title=Rendered game and save::'+json.dumps(result),flush=True)
    (runner.OUT/'shop-check.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    try:run()
    except Exception:
        print('::error title=Local Shop check::'+(' | '.join(traceback.format_exc(limit=6).splitlines())[-2300:]).replace('%','%25'),flush=True)
        runner.screen('shop-check-failure.png');raise
