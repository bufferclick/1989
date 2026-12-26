"""Live smoke test on an empty AVD. Only install the previous public APK with adb.
The previous shipping player must discover, download, and verify the new one by itself.
Accept the two visible Update prompts; pull back the installed APK for comparison.
"""
import hashlib
import json
from pathlib import Path
import re
import sys
import time

from retained_library import PKG, RESULTS, TMP, ui, verified

from upgrade_pair import pair, edition_code

PREVIOUS, EDITION = pair()
CODE = edition_code(EDITION)
INSTALLERS = {'com.android.packageinstaller', 'com.google.android.packageinstaller',
              'com.android.permissioncontroller', 'com.google.android.permissioncontroller'}
OUT = TMP/'public-update-check'


def capture(name):
    png = ui.adb('exec-out', 'screencap', '-p')
    assert png.startswith(b'\x89PNG\r\n\x1a\n'), 'Invalid device capture'
    (OUT/name).write_bytes(png)
    return hashlib.sha256(png).hexdigest()


def installer(n, label):
    return n.get('package') in INSTALLERS and ui.label(n).lower() == label and n.get('enabled') == 'true'


def check(after_previous_install=None):
    OUT.mkdir()
    old = TMP/'previous-stable/1989.apk'
    before = verified(old, PREVIOUS)
    candidate = json.loads((RESULTS/f'v{EDITION}/record.json').read_bytes())['manager']
    assert candidate['package'] == PKG and candidate['versionCode'] == CODE and candidate['signerSha256'] == before['signerSha256']
    assert not ui.shell('pm', 'list', 'packages', PKG).strip(), 'Expected a clean Android image'
    assert b'Success' in ui.adb('install', old)
    assert re.search(fr'\bversionCode={edition_code(PREVIOUS)}\b'.encode(), ui.shell('dumpsys', 'package', PKG))
    if after_previous_install is not None:after_previous_install()
    ui.shell('am', 'start', '-W', '-n', PKG+'/app.buffer.n1989.studio.ModStudio')
    # Discovery and download must happen automatically. Report how the *actual* public
    # app surfaces the result; its Updates screen can already be ready even if the
    # foreground dialog was missed. Opening that screen does not start a manual check.
    frames = {}
    early=edition_code(PREVIOUS)>=26016
    title='New update available' if early else 'Update 1989?'
    try:
        ui.wait(lambda n: n.get('package') == PKG and ui.label(n) == title, timeout=120)
    except AssertionError:
        if early:raise  # The new player must surface discovery without opening settings.
        ui.tap(ui.control('More options')); ui.tap(ui.control('Updates'))
        status = ui.wait(lambda n: n.get('package') == PKG and ui.label(n).startswith('Installed:'))
        message = ui.label(status)
        assert f'Installed: {PREVIOUS}' in message and f'Verified v{EDITION} is ready to install.' in message, message
        ui.wait(lambda n: n.get('package') == PKG and ui.label(n).lower() == 'turn auto-check off')
        offer_ui = 'Already downloaded on entry; opened Updates and tapped Update (not Check now).'
    else:
        if early:frames['public-discovery.png'] = capture('public-discovery.png')
        ui.wait(lambda n: n.get('package') == PKG and f'Version {EDITION} is downloaded and verified.' in ui.label(n), timeout=120)
        offer_ui = f'Automatic {title} dialog on entry.'
    frames['public-offer.png'] = capture('public-offer.png')
    print('::notice title=Public update offer::'+offer_ui, flush=True)
    ui.tap(ui.wait(lambda n: n.get('package') == PKG and ui.label(n).lower() == 'update' and n.get('enabled') == 'true'))
    node = ui.wait(lambda n: installer(n, 'update') or (n.get('package') == 'com.android.settings' and ui.label(n) == 'Allow from this source'), timeout=65)
    if node.get('package') == 'com.android.settings':
        ui.tap(node); ui.shell('input', 'keyevent', 'KEYCODE_BACK')
        node = ui.wait(lambda n: installer(n, 'update'), timeout=65)
    frames['android-confirm.png'] = capture('android-confirm.png'); ui.tap(node)
    ui.wait(lambda n: n.get('package') in INSTALLERS and ui.label(n).lower() == 'app installed.', timeout=90)
    # Check the actual installation *before* leaving Android's result screen.
    assert re.search(fr'\bversionCode={CODE}\b'.encode(), ui.shell('dumpsys', 'package', PKG))
    path = ui.shell('pm', 'path', PKG).decode().strip()
    assert re.fullmatch(r'package:/data/app/[^\n]+/base\.apk', path), 'Unexpected installed package layout'
    pulled = TMP/'public-installed.apk'; ui.adb('pull', path.removeprefix('package:'), pulled, timeout=70)
    after = verified(pulled, EDITION)
    print('::notice title=Installed from automatic offer::'+after['sha256'], flush=True)
    ui.tap(ui.wait(lambda n: installer(n, 'done')))
    # Done returns asynchronously to Home; starting an activity during that transition
    # can put the launcher over the newly opened player. Do not send a second install.
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        nodes = ui.tree()
        if any(n.get('package') in INSTALLERS for n in nodes): continue
        if any(n.get('package') == PKG and ui.label(n) == EDITION for n in nodes): break
        home = [n for n in nodes if 'launcher' in n.get('package','').lower()]
        if home:
            icon = ui.find(home, lambda n: ui.label(n) == '1989' and n.get('enabled') == 'true')
            if icon is not None:
                ui.tap(icon)
            else:
                ui.shell('am', 'start', '-W', '-a', 'android.intent.action.MAIN', '-c',
                         'android.intent.category.LAUNCHER', '-n', PKG+'/app.buffer.n1989.studio.ModStudio')
            break
    else: raise AssertionError('Android installer did not return to the player or launcher')
    ui.own(EDITION)
    frames['updated-player.png'] = capture('updated-player.png')
    if CODE >= 26019 and after_previous_install is None:
        # This is the actual updated release APK, using Pages, not the rehearsal APK or feed.
        def in_player(label):
            return ui.wait(lambda n:n.get('package')==PKG and label in (n.get('text'),n.get('content-desc')),timeout=65)
        ui.tap(ui.control('Add mod'));ui.tap(ui.control('Published mods'));in_player('Published mods')
        ui.tap(ui.wait(lambda n:n.get('package')==PKG and n.get('class')=='android.widget.EditText'))
        ui.shell('input','text','Double');ui.shell('input','keyevent','KEYCODE_ENTER')
        ui.tap(in_player('Details: Double Saturation'));in_player('Back to published mods')
        frames['published-mod-details.png']=capture('published-mod-details.png')
        ui.tap(in_player('Install: Double Saturation'));in_player('Double Saturation: Added to your library.')
        assert in_player('In library: Double Saturation').get('enabled')=='false'
        ui.tap(in_player('Back to published mods'));ui.tap(in_player('Back'));in_player('1 mod loaded')
    report = dict(previous=before['sha256'], installed=after['sha256'], package=PKG, previousVersion=PREVIOUS,
                  version=EDITION, versionCode=CODE, source='Production stable channel on entry; no account, manual check, loopback server or injected APK.',
                  automaticDownload=True, offerUi=offer_ui, androidConsent=True, sha256=frames)
    (OUT/'public-update.json').write_text(json.dumps(report, indent=2)+'\n')
    print('::notice title=Live stable player update::'+json.dumps(report), flush=True)


if __name__ == '__main__':
    try:
        check()
    except Exception as e:
        print('::error title=Public update check::'+str(e)[:700].replace('%','%25').replace('\n',' | ').replace('\r',''), flush=True)
        if OUT.is_dir(): capture('last-frame.png')
        sys.exit(1)
