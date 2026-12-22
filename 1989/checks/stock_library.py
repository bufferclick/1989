"""Photograph the released manager paired with the previously identified stock APK.

This captures manager UI and its receipt, not a verdict about any game frame. The
separate off/on/off experiment in results/mobile-1.3.3 remains unchanged.
"""
import argparse
import json
import os
from pathlib import Path
import re
import time

from stock_info import MANAGER, OFFICIAL_FILE, inspect, sha256
from released_menu import MOD, TITLE, checked_control, foreground, open_manager, pair_and_import, screenshot, shell, ui


def capture(inputs, output):
    if shell('getprop', 'ro.kernel.qemu') != '1':
        raise ValueError('Use a clean disposable emulator')
    prior = json.loads((Path(__file__).parent / 'results/mobile-1.3.3/session.json').read_text())
    version = Path('1989/android/version.txt').read_text().strip()
    if not re.fullmatch(r'\d{2}\.[1-9]\d{0,2}', version):
        raise ValueError('Invalid manager edition')
    apk = inputs / f'1989.{version}.apk'
    tools = Path(os.environ['ANDROID_HOME']) / 'build-tools/35.0.0'
    game, manager = (inspect(tools / 'aapt', tools / 'apksigner', p) for p in (inputs / OFFICIAL_FILE, apk))
    feed = json.loads((inputs / 'latest.json').read_text())
    for key in ('sha256', 'bytes', 'package', 'versionName', 'signerSha256'):
        if game[key] != prior['game'][key]:
            raise ValueError('Stock input differs: ' + key)
    if not (manager['package'] == feed['package'] == MANAGER and manager['versionName'] == feed['version'] == version
            and manager['sha256'] == feed['sha256'] and manager['bytes'] == feed['bytes'] and sha256(inputs / MOD) == prior['modSha256']):
        raise ValueError('Manager or example overlay differs from the release')
    pkg = game['package']
    installed = set(shell('pm', 'list', 'packages').splitlines())
    if any('package:' + p in installed for p in (pkg, MANAGER, ui.FIXTURE)):
        raise ValueError('Unexpected prior installation')

    shell('wm', 'size', '720x1440'); shell('wm', 'density', '288')
    shell('input', 'keyevent', 'KEYCODE_WAKEUP'); shell('wm', 'dismiss-keyguard')
    shell('settings', 'put', 'secure', 'immersive_mode_confirmations', 'confirmed')
    shell('mkdir', '-p', '/sdcard/Download')
    for p in (inputs / OFFICIAL_FILE, apk):
        if b'Success' not in ui.adb('install', str(p), timeout=180):
            raise RuntimeError('Install failed: ' + p.name)
    pairing = pair_and_import(inputs, pkg)
    row = checked_control(True)
    ui.wait('No ROTO support. Files stay in 1989.'); ui.tap('Open game')
    end = time.monotonic() + 20
    while foreground() != pkg:
        if time.monotonic() >= end:
            raise RuntimeError('The selected game did not come to the foreground')
        time.sleep(.5)
    # Do not photograph the game or infer a menu effect from a successful launch.
    open_manager()
    receipt = 'Launch requested. The game has not declared ROTO support; no mod application confirmed.'
    for label in (TITLE, row, receipt, 'Open game'):
        ui.wait(label)
    if ui.find(ui.tree(), 'Launch with mods', MANAGER) is not None or foreground() != MANAGER:
        raise ValueError('Not the unsupported-game Library')
    ui.verify_manager_pixels('Stock-paired Library')
    output.mkdir(exist_ok=True, parents=True)
    shot = 'library.png'; screenshot(output, shot)
    if foreground() != MANAGER:
        raise RuntimeError('The manager lost focus during capture')
    record = dict(screen='Library (manager, not game menu)', deviceApi=shell('getprop', 'ro.build.version.sdk'),
                  manager=manager, game=game, pairing=pairing, modSha256=sha256(inputs / MOD), enabled=row,
                  receipt=receipt, screenshotSha256=sha256(output / shot))
    (output / 'capture.json').write_text(json.dumps(record, indent=2) + '\n')
    print(receipt)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('inputs', type=Path); ap.add_argument('output', type=Path); args = ap.parse_args()
    capture(args.inputs, args.output)
