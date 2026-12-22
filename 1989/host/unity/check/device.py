"""Exercise the exact author-side Java adapter via Android Files and the released manager. No game installed."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'checks'))
from released_menu import MANAGER, android_file, index_file, open_manager, shell, ui

HOST = 'app.buffer.readercheck'
def verify(inputs):
    assert shell('getprop','ro.kernel.qemu') == '1'
    for pkg in (HOST,MANAGER,ui.FIXTURE): assert 'package:'+pkg not in shell('pm','list','packages').splitlines()
    shell('wm','size','720x1440');shell('wm','density','288');shell('input','keyevent','KEYCODE_WAKEUP');shell('wm','dismiss-keyguard');shell('mkdir','-p','/sdcard/Download')
    for name in ('1989.26.6.apk','Reader.apk'): assert b'Success' in ui.adb('install',str(inputs/name))
    shell('am','start','-W','-n',HOST+'/.Readout');ui.wait('No subtitle',HOST)
    open_manager();ui.tap('Setup tab');android_file(inputs/'Reader.apk');ui.tap('Identify from APK');index_file('Reader.apk');ui.tap('Pair');ui.wait('Open game')
    android_file(inputs/'Legacy-Granny.roto');ui.tap('import .roto(s)');index_file('Legacy-Granny.roto');ui.wait('Legacy: Granny');ui.tap('Launch with mods');ui.wait('Legacy: Granny',HOST)
    shell('input','keyevent','KEYCODE_BACK');ui.wait('The game opened overlay data. It has not confirmed applying it.')
    ui.tap('Launch with mods');ui.wait('Legacy: Granny',HOST);ui.tap('Confirm displayed text',HOST);ui.wait('Confirmed',HOST);shell('input','keyevent','KEYCODE_BACK')
    ui.wait('Game confirmed: Legacy: Granny (overlay/menu/subtitle.txt). 1 resource(s) acknowledged on the last launch.')
    ui.tap('Manage overlay, Legacy: Granny');ui.tap('Disable');ui.tap('Open game');ui.wait('No subtitle',HOST);assert ui.find(ui.tree(),'Confirm displayed text',HOST) is None
    shell('input','keyevent','KEYCODE_BACK');ui.wait('Launch requested with no enabled mods.')
    print('::notice title=Reader integration::Released manager + original mod + exact Android reader: direct default, read without ACK, explicit post-display ACK and disabled default passed. Not a Unity or stock-game menu test.')

if __name__=='__main__':
    try: verify(Path(sys.argv[1]))
    except Exception as e:
        print('::error title=Reader integration::'+str(e).replace('%','%25').replace('\n',' ')[:2000]);raise
