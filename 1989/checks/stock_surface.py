"""Shared setup for follow-up observations on a dedicated, initially empty API 34 emulator."""
import os
from pathlib import Path
from play_menu import GAME, GAME_HASH, adb, ready_home
from stock_info import LISTED_BYTES, inspect

LAUNCH='com.unity3d.player.UnityPlayerActivity'
CERT='d3c47cabef7a88f5f80298d37e3579acc91aeb7b96755263cc21602e70d12211'

def install_stock(apk, before_install=None):
    assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and adb('shell','getprop','ro.kernel.qemu')=='1' and adb('shell','getprop','ro.build.version.sdk')=='34'
    for p in (GAME,'app.buffer.n1989','app.buffer.lanternroom'):
        assert not adb('shell','pm','list','packages',p), 'Start on an empty test device'
    t=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0';game=inspect(t/'aapt',t/'apksigner',apk)
    assert (game['sha256'],game['bytes'],game['package'],game['versionName'],game['versionCode'],game['signerSha256'],game['launcher'])==(GAME_HASH,LISTED_BYTES,GAME,'1.3.3',1,[CERT],LAUNCH)
    adb('shell','wm','size','720x1440');adb('shell','wm','density','288');adb('shell','svc','power','stayon','true')
    adb('shell','settings','put','system','screen_off_timeout','600000');adb('shell','settings','put','secure','immersive_mode_confirmations','confirmed')
    adb('shell','input','keyevent','KEYCODE_WAKEUP');adb('shell','wm','dismiss-keyguard');ready_home()
    if before_install is not None:
        before_install();ready_home()
    assert 'Success' in adb('install',str(apk),timeout=180);ready_home();return game

def cold():
    adb('shell','am','force-stop',GAME)
    assert 'Status: ok' in adb('shell','am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000','-n',GAME+'/'+LAUNCH,timeout=90)
