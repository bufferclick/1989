"""Android library migration through real UI. No game, shipping key or public server needed."""
import hashlib
import json
import os
import sys
import threading
import traceback
from collections import Counter
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / '1989/apk-check/ci'))
import device as ui

D = Path(os.environ['RUNNER_TEMP']) / 'catalogue-test'
PKG = ui.PKG = 'app.buffer.n1989.player.rehearsal'
ACTIVITY = 'app.buffer.n1989.studio.ModStudio'
STACK = ROOT / '1989/mods'
OLD = ROOT / '1989/mod-studio/ci/fixtures/Performance-Stats-26.13.roto'
STATS = 'buffer.performance-stats'
BETTER = 'buffer.better-controls'
DOUBLE = 'buffer.double-saturation'
LEGACY_ROW = 'Legacy: Granny, By Buffer, In use'
POCKET_ROW = 'Pocket Menu, By bufferclick, In use'
OFF_ROW = 'Performance Stats, By bufferclick, Off'
BETTER_ROW = 'Better Controls, By bufferclick, In use'


def pack_path(r):
    return f"/packs/{r['sha256']}/{r['file'].rsplit('/', 1)[-1]}"


class Website:
    """Serve public-format cards and actual reviewed bytes to the emulator over adb reverse."""
    def __init__(self):
        self.rows = json.loads((ROOT / '1989roto/web/src/mod-releases.json').read_bytes())
        self.extra = json.loads((D / 'site-updates.json').read_bytes())
        self.rows += self.extra
        sys.path.insert(0,str(ROOT/'1989roto/tools'))
        from catalogue import release
        self.edition='26.23'; self.offer_better=False
        self.edition_files=['Custom-Music.roto','Unlock-All.roto','Dynamic-Joystick.roto','No-Annoying-Controls.roto']
        self.minimum=dict.fromkeys(self.edition_files[:2],'26.20')|dict.fromkeys(self.edition_files[2:],'26.23')
        self.next_better=release(STACK/'Better-Controls.roto',tag='roto-mods-26.23')|{'requiresPlayer':'26.23'}
        self.batch=[release(STACK/name,tag='roto-mods-'+self.minimum[name])|{'requiresPlayer':self.minimum[name]} for name in self.edition_files]
        self.cards = json.loads((D / 'cards.json').read_bytes())
        assert {m['id'] for m in self.cards} == {r['id'] for r in self.rows}
        self.paths = {r['id']: pack_path(r) for r in self.rows}
        self.assets = {}
        for r in self.rows:
            folder=ROOT/'1989/mod-studio/ci/fixtures/public-26.22' if r['id']==BETTER else STACK
            data=(folder / r['file'].rsplit('/',1)[1]).read_bytes()
            assert len(data) == r['bytes'] and hashlib.sha256(data).hexdigest() == r['sha256']
            self.assets[pack_path(r)] = data
        # Genuine, earlier pack in the same family, not an invented version/size/digest.
        old = OLD.read_bytes()
        self.older=json.loads((ROOT/'1989roto/web/src/legacy-stats.json').read_bytes())
        assert hashlib.sha256(old).hexdigest()==self.older['sha256']
        self.assets[pack_path(self.older)] = old
        self.mode = 'current'
        self.damage = False
        self.gets = []

    def response(self, path):
        if path == '/catalogue.json':
            cards, rows, paths = self.cards, self.rows, self.paths
            if self.mode == 'mismatch':  # Display differs but the reviewed file does not match the displayed version.
                cards = [m | {'version': '1.1'} if m['id'] == STATS else m for m in cards]
            elif self.mode == 'older':  # A fully verified, downloadable OLDER revision must not replace 1.1.
                cards = [m | {'version': '1.1', 'download': self.older['file']} if m['id'] == STATS else m for m in cards]
                rows = [self.older if r['id'] == STATS else r for r in rows]
                paths = paths | {STATS: pack_path(self.older)}
            local = {r['id'] for r in self.extra}
            return json.dumps(dict(schema=1, mods=[m for m in cards if m['id'] not in local],
                                   siteMods=[m for m in cards if m['id'] in local], updates=[], siteUpdates=self.extra,
                                   playerUpdates=[r for r in rows if r['id'] not in local], siteFiles=paths)).encode()
        if path=='/official-mods.json':
            return json.dumps(dict(schema=1,tag='roto-mods-'+self.edition,channel='stable',playerUpdates=self.batch+([self.next_better] if self.offer_better else []))).encode()
        if path.lstrip('/') in self.edition_files+['Better-Controls.roto']:
            self.gets.append(path);return (STACK/path[1:]).read_bytes()
        if path in self.assets:
            self.gets.append(path)
            data = self.assets[path]
            if self.damage and path == self.paths[BETTER]:
                return data[:-1] + bytes([data[-1] ^ 1])
            return data
        return {'/refs': b'[]', '/catalog.json': b'null'}.get(path)

    @contextmanager
    def serve(self):
        site = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                data = site.response(self.path)
                if data is None:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        with ThreadingHTTPServer(('127.0.0.1', 18789), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                ui.adb('reverse', 'tcp:18789', 'tcp:18789')
                yield
            finally:
                server.shutdown()
                thread.join()
                ui.adb('reverse', '--remove', 'tcp:18789')


def node(text):
    return ui.wait(lambda n: n.get('package') == PKG and text in (n.get('text'), n.get('content-desc')))


def tap(text):
    n = node(text)
    assert n.get('enabled') == 'true', f'Unexpected disabled control: {text}'
    ui.tap(n)


def start():
    ui.shell('am', 'force-stop', PKG)
    assert b'Status: ok' in ui.shell('am', 'start', '-W', '-n', PKG + '/' + ACTIVITY)


def imported(path, name):
    ui.push(path, name)
    tap('Add mod')
    tap('Choose .roto files')
    ui.file_row(name)


def check_order(rows):
    labels = [n.get('content-desc', '') for n in ui.tree() if n.get('package') == PKG]
    assert [s for s in labels if s in rows] == rows, labels


def downloads():
    # Only the test-owned Files inputs on this fresh AVD. Check the contents, too.
    names = ui.shell('ls', '-1', '/sdcard/Download').decode().splitlines()
    assert set(names) == {'Legacy-Granny.roto', 'Before-upgrade.roto', 'Prior-Stats.roto','BuiltInNow.roto'}, names
    return {n: ui.shell('sha256sum', '/sdcard/Download/' + n).split()[0].decode() for n in names}


def browse(count):
    tap('Add mod')
    tap('Published mods')
    node('Published mods')
    node(f'{count} of {count} mods')


def search(word, count):
    ui.tap(ui.wait(lambda n: n.get('class') == 'android.widget.EditText' and n.get('package') == PKG))
    ui.shell('input', 'text', word)
    if b'mInputShown=true' in ui.shell('dumpsys', 'input_method'):
        ui.shell('input', 'keyevent', 'KEYCODE_BACK')
    node(f'1 of {count} mods')


def check():
    site = Website()
    with site.serve():
        ui.shell('wm', 'size', '720x1440')
        ui.shell('wm', 'density', '225')
        ui.shell('wm', 'dismiss-keyguard')
        ui.shell('mkdir', '-p', '/sdcard/Download')
        assert b'Success' in ui.adb('install', D / 'previous.apk')
        start()
        node('26.13')
        imported(STACK / 'Legacy-Granny.roto', 'Legacy-Granny.roto')
        node(LEGACY_ROW)
        imported(D / 'old-family.roto', 'Before-upgrade.roto')
        node(POCKET_ROW)
        imported(OLD, 'Prior-Stats.roto')
        tap('Performance Stats, By bufferclick, In use')
        tap('Turn off')
        node(OFF_ROW)
        check_order([OFF_ROW, POCKET_ROW, LEGACY_ROW])
        imported(ROOT/'1989/mod-studio/ci/fixtures/public-26.17/No-Start-Credits.roto','BuiltInNow.roto')

        # No uninstall/clear and no edits to the private database. A real package update.
        assert b'Success' in ui.adb('install', '-r', D / 'current.apk')
        start()
        edition = (ROOT / '1989/mod-studio/version.txt').read_text().strip()
        node(edition)
        node('1 mod can be updated')
        node('2 mods loaded')
        check_order([OFF_ROW + ', update available', LEGACY_ROW])
        assert all(not any(x in ui.label(n) for x in ('Pocket Menu','No Start Credits')) for n in ui.tree())
        # A browser offer must not fetch/replace even after tapping the row.
        before_gets=site.gets[:];total=len(site.cards)+len(site.batch);browse(total);search('Performance',total)
        tap('Update: Performance Stats');node('Update this mod?');ui.shell('input','keyevent','KEYCODE_BACK');tap('Back');node('1 mod can be updated');assert site.gets==before_gets
        tap('Update all');node('Update this mod?');ui.shell('input','keyevent','KEYCODE_BACK');node('1 mod can be updated');assert site.gets==before_gets
        tap('Update all');node('Update this mod?');ui.tap(ui.wait(lambda n:n.get('resource-id','').endswith('/button1') and ui.label(n).casefold()=='update'))
        node('1 mod updated')
        check_order([OFF_ROW, LEGACY_ROW])
        tap('Dismiss')
        imported(D / 'old-family.roto', 'Before-upgrade.roto')
        ui.wait(lambda n: n.get('package') == PKG and 'This mod has been retired.' in ui.label(n))
        node('2 mods loaded')

        before = downloads()
        total = len(site.cards)+len(site.batch)
        browse(total)
        tap('Filter by category')
        tap('Gameplay')
        search('Better', total)
        node('Better Controls')
        node('By bufferclick · Gameplay · v1.0')
        node('Better Controls icon')
        (D / 'catalogue.png').write_bytes(ui.adb('exec-out', 'screencap', '-p'))
        tap('Details: Better Controls')
        node('Back to published mods');node('Requires player 26.18 or later')
        (D / 'published-mod-details.png').write_bytes(ui.adb('exec-out', 'screencap', '-p'))
        site.damage = True
        tap('Install: Better Controls')
        node('Not changed: Mod download did not match the catalogue.')
        site.damage = False
        tap('Install: Better Controls')
        node('Better Controls: Added to your library.')
        assert node('In library: Better Controls').get('enabled') == 'false'
        tap('Back to published mods');node('In library: Better Controls')
        tap('Back')
        node('3 mods loaded')
        retained = [BETTER_ROW, OFF_ROW, LEGACY_ROW]
        check_order(retained)

        for mode, reason in [('mismatch', 'No verified file'), ('older', 'Installed version kept')]:
            site.mode = mode
            start()
            diff = f'{OFF_ROW}, Website v1.1 · {reason}'
            node(diff)
            check_order([BETTER_ROW, diff, LEGACY_ROW])
            node('Website version differs for 1 installed mod. No automatic replacement.')
        browse(total)
        search('Performance', total)
        assert node('Newer version installed: Performance Stats').get('enabled') == 'false'
        site.mode = 'current'
        start()
        browse(total)
        search('Double', total)
        tap('Install: Double Saturation')
        node('Double Saturation: Added to your library.')
        assert node('In library: Double Saturation').get('enabled') == 'false'
        tap('Back')
        node('4 mods loaded')
        browse(total)
        assert total==11
        for name in site.edition_files:
            title=Path(name).stem.replace('-',' ')
            search(title.replace(' ','%s'),total);tap('Details: '+title);node('Requires player '+site.minimum[name]+' or later')
            tap('Install: '+title);node(title+': Added to your library.');node('In library: '+title)
            tap('Back to published mods');tap('Back');browse(total)
        # Publish the same reviewed family at 1.1 without altering the old website
        # card. The offer must be visible on Home; cancelling must leave v1.0.
        tap('Back');node('8 mods loaded');site.offer_better=True;start();node('1 mod can be updated');node(BETTER_ROW+', update available')
        browse(total);tap('Filter by category');tap('Gameplay');search('Better',total);before_update=site.gets[:];tap('Update: Better Controls');node('Update this mod?');ui.shell('input','keyevent','KEYCODE_BACK');node('Update: Better Controls');assert before_update==site.gets
        tap('Update: Better Controls');node('Update this mod?');ui.tap(ui.wait(lambda n:n.get('resource-id','').endswith('/button1') and ui.label(n).casefold()=='update'));node('Better Controls: Updated to v1.1.');tap('Back');node(BETTER_ROW);browse(total)
        ui.tap(ui.wait(lambda n:n.get('class')=='android.widget.EditText' and n.get('package')==PKG))
        ui.shell('input','text','Lantern');node(f'0 of {total} mods');node('No matching mods')
        expected = [STATS, BETTER, BETTER, DOUBLE]
        assert site.gets == [site.paths[k] for k in expected]+['/'+n for n in site.edition_files]+['/Better-Controls.roto'], site.gets
        assert downloads() == before
        result = dict(source=os.environ['GITHUB_SHA'], edition=edition, run=int(os.environ['GITHUB_RUN_ID']),
                      siteCards=len(site.cards),publishedCards=total,editionFiles=site.edition_files,controlsUpdate=['1.0','1.1'],cancelledBeforeDownload=True,unlistedLegacyKept=True, publishedModDetails=True, retiredRowRemoved=True, retiredImportRefused=True, retainedOrder=retained,
                      retainedOff=True, privateInstall=True, corruptFileRejected=True, websiteOlderReported=True,
                      verifiedDowngradeDisabled=True, sharedDownloadsUnchanged=True, verifiedPaths=site.gets)
        (D / 'catalogue-device.json').write_text(json.dumps(result, indent=2) + '\n')
        print('::notice title=Native catalogue on Android::' + json.dumps(result), flush=True)


if __name__ == '__main__':
    try:
        check()
    except Exception:
        crash=ui.adb('logcat','-b','crash','-d','-t','80').decode(errors='replace')
        if PKG in crash:print('::notice title=Catalogue Android crash::'+' | '.join(crash.splitlines()[-34:])[:3000],flush=True)
        (D / 'failure.png').write_bytes(ui.adb('exec-out', 'screencap', '-p'))
        print('::error title=Catalogue device check::' + ' | '.join(traceback.format_exc(limit=6).splitlines())[-2400:], flush=True)
        raise
