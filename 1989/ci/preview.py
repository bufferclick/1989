"""Record the installed, signed APK exercising Android Files and its real stack UI.

Only the paired *game* is a fixture. No debug hooks, edits to app storage, mock
screens, or touches at hard-coded device coordinates. Non-shipping test data.
"""
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

PKG = 'app.buffer.n1989'
FIXTURE = PKG + '.capturefixture'
OUT = Path('deliver')


def adb(*args, timeout=30):
    return subprocess.check_output(['adb', *args], timeout=timeout)


def tree():
    path = '/data/local/tmp/1989-window.xml'
    data = adb('shell', 'uiautomator', 'dump', path)
    if b'dumped to' not in data:
        return []
    return list(ET.fromstring(adb('shell', 'cat', path)).iter('node'))


def in_pkg(node, pkg):
    return node.get('package', '').endswith('documentsui') if pkg == 'files' else node.get('package') == pkg


def find(nodes, label, pkg):
    return next((n for n in nodes if in_pkg(n, pkg) and n.get('enabled') == 'true'
                 and label in (n.get('text'), n.get('content-desc'))), None)


def touch(node):
    x, y, xx, yy = map(int, re.findall(r'-?\d+', node.attrib['bounds']))
    assert xx > x and yy > y, node.attrib
    x, y = str((x + xx) // 2), str((y + yy) // 2)
    # A short press lets the pressed treatment be visible; this is not a long press.
    adb('shell', 'input', 'swipe', x, y, x, y, '105')


def labels(nodes):
    return [(n.get('package'), n.get('text') or n.get('content-desc')) for n in nodes
            if n.get('text') or n.get('content-desc')][:60]


def wait(label, pkg=PKG):
    nodes = []
    for _ in range(4):
        nodes = tree()
        node = find(nodes, label, pkg)
        if node is not None:
            return node
    raise RuntimeError(f'{label!r} missing in {pkg}: {labels(nodes)}')


def tap(label, pkg=PKG):
    print('Tap:', label, flush=True)
    touch(wait(label, pkg))


def import_sample(name, title, manager=PKG):
    tap('import .roto(s)', manager)
    # Recents can be empty on first launch. Downloads contains our two real documents.
    for _ in range(4):
        nodes = tree()
        file = find(nodes, name, 'files')
        if file is not None:
            touch(file)
            wait(title, manager)
            return
        downloads = find(nodes, 'Downloads', 'files')
        if downloads is not None:
            touch(downloads)
            continue
        drawer = next((n for n in nodes if in_pkg(n, 'files') and n.get('content-desc') in
                       ('Show roots', 'Open navigation drawer', 'Show locations')), None)
        if drawer is not None:
            touch(drawer)
    raise RuntimeError(f'Android Files did not list {name}: {labels(nodes)}')


def verify_manager_pixels(page):
    # Read the unmodified frame buffer, not a grayscale filter. Exclude OS-owned status/navigation
    # bars. Tiny (<=2/255) channel differences from compositing are not an accent color.
    raw = adb('exec-out', 'screencap')
    width, height, fmt = struct.unpack_from('<III', raw)
    header = len(raw) - width * height * 4
    if fmt not in (1, 2) or header not in (12, 16) or min(width, height) < 320:
        raise ValueError('Unexpected raw Android capture format')
    inset = height // 18
    pixels = raw[header + inset * width * 4:header + (height - inset) * width * 4]
    colored = black = white = 0
    for r, g, b in zip(pixels[0::4], pixels[1::4], pixels[2::4]):
        if max(r, g, b) - min(r, g, b) > 2: colored += 1
        if max(r, g, b) <= 32: black += 1
        if min(r, g, b) >= 245: white += 1
    total = len(pixels) // 4
    if colored or min(black, white) < total // 100:
        raise ValueError(f'{page}: {colored} chromatic pixels, {black} dark, {white} light out of {total}')
    print(f'{page}: verified raw monochrome manager surface ({total} pixels).', flush=True)


def capture():
    version = Path('1989/android/version.txt').read_text().strip()
    adb('uninstall', PKG)
    adb('install', str(OUT / f'1989.{version}.apk'))
    adb('shell', 'wm', 'size', '864x1872')
    adb('shell', 'wm', 'density', '336')
    for key in ('window_animation_scale', 'transition_animation_scale', 'animator_duration_scale'):
        adb('shell', 'settings', 'put', 'global', key, '1')
        assert float(adb('shell', 'settings', 'get', 'global', key)) == 1.0
    adb('shell', 'input', 'keyevent', 'KEYCODE_WAKEUP')
    adb('shell', 'wm', 'dismiss-keyguard')
    adb('shell', 'mkdir', '-p', '/sdcard/Download')
    src = Path('1989/android/app/src')
    for path, name in [(src / 'test/resources/sample.roto', 'field-clock.roto'),
                       (Path('1989/mods/Legacy-Granny.roto'), 'legacy-granny.roto')]:
        adb('push', str(path), '/sdcard/Download/' + name)
        adb('shell', 'am', 'broadcast', '-a', 'android.intent.action.MEDIA_SCANNER_SCAN_FILE',
            '-d', 'file:///sdcard/Download/' + name)
    adb('shell', 'am', 'start', '-W', '-n', PKG + '/.Desk')
    # Fresh signed installation: a prior run's persisted status cannot satisfy the live check.
    subprocess.run([sys.executable, str(Path(__file__).with_name('live-edition.py'))], check=True)
    tap('Setup tab')
    tap('Confirm game')
    tap(FIXTURE)
    tap('Pair')
    import_sample('field-clock.roto', 'Field Clock')
    # Start from a settled, paired Library, then record a second import and a priority change.
    time.sleep(6.2)
    remote = '/sdcard/1989-interface.mp4'
    adb('shell', 'rm', '-f', remote)
    proc = subprocess.Popen(['adb', 'shell', 'screenrecord', '--size', '576x1248', '--bit-rate',
                             '2800000', '--time-limit', '110', remote])
    try:
        time.sleep(.8)
        import_sample('legacy-granny.roto', 'Legacy: Granny')
        tap('Manage overlay, Field Clock')
        wait('Move up'); verify_manager_pixels('Edit dialog'); tap('Move up')
        nodes = tree()
        entries = [find(nodes, s, PKG) for s in ('Field Clock', 'Legacy: Granny')]
        assert all(e is not None for e in entries) and int(re.findall(r'\d+', entries[0].get('bounds'))[1]) < int(re.findall(r'\d+', entries[1].get('bounds'))[1]), 'Rows did not change order'
        tap('Links tab'); wait('Project links'); verify_manager_pixels('Links')
        tap('Setup tab'); wait('Game setup'); verify_manager_pixels('Setup')
        tap('Library tab')
        wait('Field Clock'); verify_manager_pixels('Library')
        png = adb('exec-out', 'screencap', '-p')
        assert png[:8] == b'\x89PNG\r\n\x1a\n' and min(struct.unpack('>II', png[16:24])) >= 320
        (OUT / '1989-library.png').write_bytes(png)
        tap('Launch with mods')
        wait('1989 TEST HOST • NOT THE STOCK GAME', FIXTURE)
        title = wait('Granny Legacy', FIXTURE); subtitle = wait('Legacy: Granny', FIXTURE)
        bounds = lambda n: list(map(int, re.findall(r'-?\d+',n.get('bounds'))))
        assert bounds(subtitle)[1] >= bounds(title)[3], 'Subtitle is not below the title'
        (OUT / '1989-test-host.png').write_bytes(adb('exec-out','screencap','-p'))
        adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
        wait('Game confirmed: Legacy: Granny (overlay/menu/subtitle.txt). 1 resource(s) acknowledged on the last launch.')
    finally:
        # Signal screenrecord on Android so the file gets its MP4 index before pulling it.
        pids = subprocess.run(['adb', 'shell', 'pidof', 'screenrecord'], capture_output=True).stdout.split()
        for pid in pids:
            if pid.isdigit():
                adb('shell', 'kill', '-2', pid.decode())
        try:
            proc.wait(timeout=12)
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=5)
    adb('pull', remote, str(OUT / '1989-motion.mp4'))
    clip = (OUT / '1989-motion.mp4').read_bytes()
    if len(clip) < 8192 or b'ftyp' not in clip[:64] or b'moov' not in clip:
        raise ValueError('Android did not finalize a valid MP4')
    tap('Manage overlay, Legacy: Granny'); tap('Disable'); tap('Launch with mods')
    wait('Granny Legacy', FIXTURE); assert find(tree(), 'Legacy: Granny', FIXTURE) is None, 'Disabled mod still rendered'
    (OUT / '1989-test-host-disabled.png').write_bytes(adb('exec-out','screencap','-p'))
    adb('shell', 'input', 'keyevent', 'KEYCODE_BACK'); wait('Launch requested. Waiting for the game to read and confirm its mods.')
    print(f'Signed V{version}, standard Android Files, two imports, real stack and tab motion. '
          f'PNG: {len(png)} bytes; MP4: {len(clip)} bytes.')


if __name__ == '__main__':
    try:
        capture()
    except Exception as error:
        msg = str(error).replace('%', '%25').replace('\n', '%0A').replace('\r', '%0D')
        print(f'::error title=Android screen capture::{msg[:3500]}', flush=True)
        raise
