"""Numbered, side-by-side public APKs. No stable signing key, stable tag or update feed."""
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from automatic import identity
from release import BRANCH, NAME, REPO, api, check, check_standalone_player, gh, sha
from upgrade_pair import HERE, edition_code, library_label, pair

ROOT = HERE.parents[2]
PLAYER = 'app.buffer.n1989.player'
LAUNCHER = 'app.buffer.n1989.studio.ModStudio'
URL = 'https://github.com/' + REPO
VERSION_FILE = '1989/mod-studio/version.txt'
MODE_MESSAGE = 'This is a side-by-side preview, not the stable player update channel.'
MAX_APK = 16 * 1024**2
# Recipes, the player-authored frame host, a license and Android's baseline profiles.
# Review any new asset before distributing it. Do not package a build output directory.
ASSETS = {'assets/' + s for s in (
    'profile.json', 'wake.json', 'intro.json', 'world.json', 'room-layouts.json', 'frame-meter.json',
    'frame-meter.bin', 'licenses/Material-Icons-Apache-2.0.txt', 'dexopt/baseline.prof', 'dexopt/baseline.profm')}


def tag(version):
    edition_code(version)
    return '1989-player-preview-v' + version


def asset_url(release_tag, name):
    return f'{URL}/releases/download/{release_tag}/{name}'


def check_request(old, new, ticket):
    if edition_code(new) > edition_code(old):
        return  # A deliberate version bump; no second request is required.
    check(old == new and ticket is not None and ticket['edition'] == new and
          type(ticket['attempt']) is int and ticket['attempt'] > 0, 'Not a request for this preview edition')


def has_tag(t):
    return any(r['ref'] == 'refs/tags/' + t for r in api('git/matching-refs/tags/' + t))


def asset_matches(asset, release_tag, name, data):
    check((asset['name'], asset['state'], asset['size'], asset['digest'], asset['browser_download_url']) ==
          (name, 'uploaded', len(data), 'sha256:' + sha(data), asset_url(release_tag, name)),
          'Public release asset does not match: ' + name)


def preflight():
    head = identity(); previous, version = pair()
    before = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_bytes())['before']
    check(re.fullmatch('[0-9a-f]{40}', before), 'Missing push base')
    old = subprocess.check_output(['git', 'show', before + ':' + VERSION_FILE], text=True).strip()
    ticket_path = HERE / 'preview-request.json'
    paths = subprocess.check_output(['git', 'diff', '--name-only', '--no-renames', before, head], text=True).splitlines()
    ticket = json.loads(ticket_path.read_bytes()) if str(ticket_path.relative_to(ROOT)) in paths else None
    check_request(old, version, ticket)
    check(json.loads(gh('api', 'repos/' + REPO))['private'] is False, 'A preview must be public')
    check(not has_tag(tag(version)), 'This preview tag is already issued; never replace its APK')

    # Fetch only the real public baseline for the side-by-side installation test.
    t = '1989-player-v' + previous
    rel = api('releases/tags/' + t)
    check(rel['tag_name'] == t and not rel['draft'] and not rel['prerelease'], 'Not a published stable baseline')
    d = Path(os.environ['RUNNER_TEMP']) / 'previous-stable'; d.mkdir()
    subprocess.run(['gh', 'release', 'download', t, '-R', REPO, '-p', NAME, '-p', 'latest.json', '-D', d], check=True)
    for name, limit in [(NAME, MAX_APK), ('latest.json', 8192)]:
        a, = [a for a in rel['assets'] if a['name'] == name]
        check(0 < a['size'] <= limit, 'Unexpected baseline asset size')
        asset_matches(a, t, name, (d/name).read_bytes())


def check_apk(data):
    check(0 < len(data) <= MAX_APK, 'Unexpected player APK size')
    check_standalone_player(data)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        check(all(p in ASSETS for p in z.namelist() if p.startswith('assets/')), 'Unreviewed packaged asset')
        check(not any(p.lower().endswith(('.obb', '.aab', '.pk8', '.pem', '.key', '.pfx')) for p in z.namelist()),
              'Unexpected game archive or signing material')


def check_identity(manager, feed, previous, version):
    code = edition_code(version)
    check((feed['schema'], feed['channel'], feed['package'], feed['version'], feed['versionCode']) ==
          (1, 'stable', PLAYER, previous, edition_code(previous)), 'Wrong stable baseline')
    check((manager['package'], manager['versionName'], manager['versionCode'], manager['minSdk'],
           manager['label'], manager['launcher']) ==
          (PLAYER + '.preview' + version.replace('.', ''), version, code, '28', '1989', LAUNCHER),
          'Expected the numbered preview, not a permanent player, game or rehearsal APK')
    cert, = manager['signerSha256']
    check(re.fullmatch('[0-9a-f]{64}', cert) and re.fullmatch('[0-9a-f]{64}', feed['signerSha256']) and
          cert != feed['signerSha256'] and not manager['unityLibrary'] and not manager['il2cppLibrary'],
          'Expected a separately signed standalone player')


def device():
    head = identity(); previous, version = pair(); tmp = Path(os.environ['RUNNER_TEMP'])
    sys.path[:0] = [str(ROOT/'1989/checks'), str(ROOT/'1989/apk-check/ci')]
    import device as ui
    from stock_info import inspect

    tools = Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0'
    base = tmp/'previous-stable'/NAME; apk = tmp/'studio/out'/NAME
    old, m = [inspect(tools/'aapt', tools/'apksigner', f) for f in (base, apk)]
    feed = json.loads((base.parent/'latest.json').read_bytes()); check_identity(m, feed, previous, version)
    check((old['package'], old['versionName'], old['versionCode'], old['bytes'], old['sha256'], old['signerSha256']) ==
          (PLAYER, previous, edition_code(previous), feed['bytes'], feed['sha256'], [feed['signerSha256']]),
          'Baseline APK and its published stable feed differ')
    check_apk(apk.read_bytes())
    check(ui.shell('getprop','ro.kernel.qemu').strip() == b'1' and ui.shell('getprop','ro.build.version.sdk').strip() == b'34'
          and not ui.shell('pm','list','packages',PLAYER).strip(), 'Expected a clean Android 14 emulator')
    # No injected update server, no -r, no uninstall and no data clearing. The stock game is not installed.
    for mode in ('wifi','data'): ui.shell('svc',mode,'disable')
    ui.shell('input','keyevent','KEYCODE_WAKEUP'); ui.shell('wm','dismiss-keyguard')
    ui.shell('wm','size','840x1680'); ui.shell('wm','density','240')

    def launch(manager):
        ui.PKG = manager['package']
        ui.shell('am','start','-W','-n',ui.PKG+'/'+LAUNCHER); ui.own(manager['versionName'])

    def read_installed(manager):
        path = ui.shell('pm','path',manager['package']).decode().strip()
        check(re.fullmatch(r'package:/data/app/\S+/base\.apk', path), 'Not a single installed APK')
        dest = tmp/'readback.apk'; ui.adb('pull',path.removeprefix('package:'),dest)
        check(sha(dest.read_bytes()) == manager['sha256'], 'Installed APK differs')

    check(b'Success' in ui.adb('install',base), 'Stable installation failed'); launch(old); ui.own('0 mods loaded')
    mod = ROOT/'1989/mods/Legacy-Granny.roto'
    ui.push(mod,mod.name); ui.tap(ui.control('Add mod')); ui.tap(ui.control('Choose .roto files')); ui.file_row(mod.name)
    marker = library_label(previous, 'Legacy: Granny', 'Buffer', 'In use')
    ui.own('1 mod loaded'); ui.control(marker); ui.shell('input','keyevent','KEYCODE_HOME')
    check(b'Success' in ui.adb('install',apk), 'Side-by-side installation failed'); launch(m); ui.own('0 mods loaded')
    ui.tap(ui.control('More options')); ui.tap(ui.control('Updates')); ui.own(MODE_MESSAGE)
    read_installed(m); launch(old); ui.own('1 mod loaded'); ui.control(marker); read_installed(old)
    obs = dict(api=34, stableInstalled=old['sha256'], previewInstalled=m['sha256'],
               previewEmpty=True, stableLibraryRow=marker, previewUpdates=MODE_MESSAGE)
    info = dict(source=head, run=int(os.environ['GITHUB_RUN_ID']), manager=m, baseline=feed, device=obs)
    out = tmp/'preview-out'; out.mkdir(); shutil.copyfile(apk,out/NAME)
    (out/'preview.json').write_text(json.dumps(info,indent=2)+'\n')
    print('::notice title=Side-by-side Android check::'+json.dumps(info,separators=(',',':')),flush=True)


def notes(info):
    m = info['manager']; version = m['versionName']; previous = info['baseline']['version']
    detail = ''
    if version == '26.16':
        evidence = f"{URL}/blob/{info['source']}/1989/checks/results/mod-studio/v26.16"
        detail = f'''
**What changed from 26.15:** 26.15 waits for verification before offering an update. In the [26.16 updater rehearsal]({evidence}/available-before-download.png), **New update available** appeared before the APK finished downloading. **Update** stayed disabled until verification, and Android still asked for confirmation. This preview does **not** receive stable player updates, so installing it won't trigger that dialog.

**Why 26.16 is a preview:** the signed game sometimes stayed on a black or dim title screen; the four-room playthrough and stock restoration did not pass. [Stable release hold and Android results]({evidence}/hold.json).
'''
    return f'''[**Download 1989 {version} preview (APK)**]({asset_url(tag(version),NAME)}) · [Stable {previous}]({URL}/releases/tag/1989-player-v{previous})

**Opt-in, side-by-side Android app.** Keep your stable player, game and data. This numbered preview installs separately, starts with an empty library and uses its own local game-signing key. It cannot update a game signed by your stable installation. Do not uninstall either app to switch. Android 9+. Player only: no game or mod packs included. [Mods are separate downloads](https://1989.ro.to/mods/).
{detail}
[Side-by-side Android 14 install and launch check]({URL}/actions/runs/{info['run']}) · Package `{m['package']}`, code `{m['versionCode']}` · {m['bytes']:,} bytes · SHA-256 `{m['sha256']}`.
'''


def verify_hosted(rel, version, data):
    t = tag(version)
    check(rel['tag_name'] == t and not rel['draft'] and rel['prerelease'] is True and len(rel['assets']) == 1,
          'Expected a public prerelease with exactly one APK and no feed')
    asset_matches(rel['assets'][0], t, NAME, data)


def publish():
    head = identity(); previous, version = pair(); t = tag(version); tmp = Path(os.environ['RUNNER_TEMP'])
    d = tmp/'preview-out'; apk = d/NAME; proof = d/'preview.json'
    check({p.name for p in d.iterdir()} == {NAME,proof.name} and all(p.is_file() and not p.is_symlink() for p in (apk,proof))
          and 0 < proof.stat().st_size < 32768 and 0 < apk.stat().st_size <= MAX_APK, 'Unexpected Android job output')
    raw = proof.read_bytes(); check(sha(raw) == os.environ['PREVIEW_RECEIPT'], 'Device receipt differs from handoff')
    info = json.loads(raw); m = info['manager']; feed = info['baseline']; obs = info['device']; data = apk.read_bytes()
    check_apk(data); check_identity(m, feed, previous, version)
    check(info['source'] == head and info['run'] == int(os.environ['GITHUB_RUN_ID']) and
          m['bytes'] == len(data) and obs['previewInstalled'] == m['sha256'] == sha(data) and obs['api'] == 34 and
          obs['stableInstalled'] == feed['sha256'] and obs['previewEmpty'] is True and obs['previewUpdates'] == MODE_MESSAGE and
          obs['stableLibraryRow'] == library_label(previous,'Legacy: Granny','Buffer','In use'), 'Wrong tested preview')
    check(json.loads(gh('api','repos/'+REPO))['private'] is False, 'A preview must be public')
    if not has_tag(t):
        check(api('git/ref/heads/'+BRANCH)['object']['sha'] == head, 'Preview request is no longer the branch tip')
        note = tmp/'preview-notes.md'; note.write_text(notes(info))
        gh('release','create',t,str(apk),'--repo',REPO,'--target',head,'--prerelease','--latest=false',
           '--title',f'1989 {version} for Android · Side-by-side preview','--notes-file',str(note))
    # A writer-only retry may verify its own release, never upload again or retag.
    check(api('git/ref/tags/'+t)['object']['sha'] == head, 'Preview tag belongs to a different source')
    verify_hosted(api('releases/tags/'+t), version, data)
    url = asset_url(t, NAME)
    with tempfile.TemporaryDirectory() as tmpdir:
        public = Path(tmpdir)/NAME
        subprocess.run(['curl','-q','--fail','--silent','--show-error','--location','--proto','=https','--proto-redir','=https',
                        '--max-filesize',str(len(data)),'--max-time','120','--retry','3','--output',public,url],check=True)
        check(public.read_bytes() == data, 'Anonymous preview download differs from the Android-tested APK')
    print(f'::notice title=Verified public preview::{url} {len(data)} {m["sha256"]}',flush=True)


if __name__ == '__main__':
    {'preflight':preflight, 'device':device, 'publish':publish}[sys.argv[1]]()
