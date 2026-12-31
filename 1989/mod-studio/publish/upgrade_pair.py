"""The actual stable handoff. Previews and daily-manager tags are not predecessors."""
from pathlib import Path
import hashlib,io,json,re,zipfile

HERE = Path(__file__).resolve().parent

def edition_code(version):
    if not re.fullmatch(r'\d{2}\.[1-9]\d{0,2}', version, re.ASCII):
        raise ValueError('Invalid player edition')
    year, minor = map(int, version.split('.'))
    return 1000 * year + minor


def pair():
    old = (HERE/'previous-stable.txt').read_text().strip()
    new = (HERE.parent/'version.txt').read_text().strip()
    if edition_code(old) >= edition_code(new):
        raise ValueError('The player must advance the previous stable edition')
    return old, new


def library_label(edition, title, creator, state):
    parts = [title, 'By ' + creator, state] if edition_code(edition) >= 26015 else [title, state]
    return ', '.join(parts)


def player_update_title(installed):
    # The already-installed binary draws the first offer, not the incoming APK.
    code = edition_code(installed)
    if code >= 26023:
        return 'new upd available'
    return 'New update available' if code >= 26016 else 'Update 1989?'


# These editions require a populated-save replay against their issued predecessor.
POPULATED_FROM = {'26.21': '26.20', '26.22': '26.21', '26.23': '26.22'}


def mod_update_badge(edition):
    # Previously issued players and their device receipts used uppercase.
    return 'update available' if edition_code(edition) >= 26018 else 'UPDATE AVAILABLE'


CREDITS_NAME = 'No-Start-Credits.roto'
CREDITS_FAMILY = '9a541bb9-3688-46f3-9add-12e3051acc94'


def credits_input(path, *, issued, candidate_sha=None):
    """The public compatibility probe uses immutable 1.0, not the player edition's working pack.
    For the prepublication game handoff the *selected build's* hash is mandatory instead.
    """
    if path.name != CREDITS_NAME or not 0 < path.stat().st_size <= 256*1024:
        raise ValueError('Missing or oversized credits input')
    raw = path.read_bytes(); digest = hashlib.sha256(raw).hexdigest()
    if issued:
        asset = json.loads((HERE.parents[1]/'checks/results/compiler/26.15/release.json').read_bytes())['assets'][CREDITS_NAME]
        url = 'https://github.com/bufferclick/1989/releases/download/roto-compiler-26.15/'+CREDITS_NAME
        if candidate_sha is not None or (asset['browser_download_url'],asset['size'],asset['digest']) != (url,len(raw),'sha256:'+digest):
            raise ValueError('Expected the originally issued No Start Credits 1.0 download')
    elif digest != candidate_sha:
        raise ValueError('Credits input does not match the selected build')
    with zipfile.ZipFile(io.BytesIO(raw)) as pack:
        manifest=json.loads(pack.read('manifest.json'))
        if pack.comment != ('1989.bundle/1:'+CREDITS_FAMILY).encode() or manifest['id'] != 'buffer.no-start-credits' or (issued and manifest['version'] != '1.0'):
            raise ValueError('Wrong credits pack family or revision')
    return dict(version=manifest['version'],bundle=CREDITS_FAMILY,sha256=digest,source='issued compiler 26.15 asset' if issued else 'selected build input')
