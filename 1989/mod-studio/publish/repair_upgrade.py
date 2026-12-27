"""Exercise 26.20's real click/picker paths before its game host is replaced.
No private-directory access, preference injection, reinstall, or debug APK.
"""
import time


def seed(r):
    from check_settings_file import export,select
    from local_game import shop,title
    game=r.COPY; intro=r.intro_tools();r.home();doc=export()
    # Make a non-default local balance and purchase using the old *public*
    # edition's document import, and observe them in the old Unity Shop.
    r.shell('mv','/sdcard/Download/global.settings','/sdcard/Download/pristine.settings')
    doc['decimals']['goldCoins']=937.;doc['integers']['grandpaOptionPurchased']=1
    select(doc,'populated.settings');r.own('Imported global.settings.',how='prefix');r.base.start(game,r.STATS_ACTIVITY);title(game);shop(game,'old-owned',937,unlocked=True)
    intro.tap(game,340,390);intro.frame(game,'old-options',r.base.REFS/'after-play-8s.png',((815,222,941,253),(626,25,827,67)))
    time.sleep(1);intro.tap(game,870,240);intro.frame(game,'old-visuals',r.base.REFS/'after-visuals.png',((60,36,217,82),(621,24,831,72)))
    time.sleep(1);intro.tap(game,720,674);time.sleep(1);intro.tap(game,720,498)
    node=lambda text:r.ui.wait(lambda n:n.get('package')==game and n.get('text')==text,timeout=20)
    # Do not force a Vulkan command-line to fake a persisted setting. This AVD
    # needs the same Android-advertised feature that made the old button visible.
    r.ui.tap(node('Vulkan'));node('Current selection: Vulkan. Changes take effect next time the game starts.')
    r.ui.tap(node('Close'));r.shell('input','keyevent','KEYCODE_HOME');r.shell('am','force-stop',game)
    # No need to deliberately crash the user's previous copy. The stored choice,
    # selected package and populated Shop now go through a normal signed update.
    return {'beforeBalance':937,'beforeOwned':True,'oldSavedRenderer':'Vulkan'}


def restored(r,observed):
    from check_settings_file import export
    from local_game import shop,title
    shop(r.COPY,'new-owned',937,unlocked=True);r.home();again=export()
    assert again['decimals']['goldCoins']==937 and again['integers']['grandpaOptionPurchased']==1
    r.base.start(r.COPY,r.STATS_ACTIVITY);title(r.COPY)
    # Open the new page and check Auto in the same game. Keeping the old pixels or
    # the package ID without the playable progress would not satisfy this check.
    tap=lambda x,y:r.intro_tools().tap(r.COPY,x,y);intro=r.intro_tools()
    tap(340,390);intro.frame(r.COPY,'repaired-options',r.base.REFS/'after-play-8s.png',((815,222,941,253),(626,25,827,67)));time.sleep(1);tap(870,240);intro.frame(r.COPY,'repaired-visuals',r.base.REFS/'after-visuals.png',((60,36,217,82),(621,24,831,72)));time.sleep(1);tap(1274,64);time.sleep(1);tap(445,384)
    r.ui.wait(lambda n:n.get('package')==r.COPY and n.get('text')=='Selected: Auto')
    observed.update(afterBalance=937,afterOwned=True,newSelectedRenderer='Auto',coldPlayable=True)
    r.base.start(r.COPY,r.STATS_ACTIVITY);title(r.COPY)
