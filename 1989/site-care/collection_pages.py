"""Read back the immutable collection reviewed for each companion Pages update. No publishing credential."""
import hashlib
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from deploy_pr6 import SITE, api, require

ROOT = Path(__file__).resolve().parents[2]
RETIRED = {'art/pocket-menu.svg', 'mods/pocket-menu/index.html', 'web/public/art/pocket-menu.svg'}


def blobs(ref):
    tree = api('git/trees/' + ref + '?recursive=1')
    require(not tree['truncated'] and all(x['type'] in {'tree', 'blob'} for x in tree['tree']), 'Incomplete Pages tree')
    return {x['path']: x for x in tree['tree'] if x['type'] == 'blob'}


def review(base, head, tree):
    # Unlike the PR-files API, account for >100 paths and rename detection. Both trees
    # and the sole parent are pinned; the counts are a human-readable cross-check.
    before, after = blobs(base), blobs(tree)
    added, removed = after.keys() - before.keys(), before.keys() - after.keys()
    kept = sum(all(after[n][k] == before[n][k] for k in ('mode','sha')) for n in after.keys() & before.keys())
    require(len(added) == 54 and len(after) - len(added) - kept == 64 and kept == 106 and removed == RETIRED,
            'Not the reviewed catalogue update')
    print(f'PR 19 {head}: 54 additions, 64 updates, 3 retired paths, 106 files unchanged.')


def withdrawn():
    rows=json.loads((ROOT/'1989roto/web/src/unlisted.json').read_bytes())
    return {path for r in rows for path in (
        f"art/{r['slug']}.svg", f"web/public/art/{r['slug']}.svg", f"mods/{r['slug']}/index.html",
        f"packs/{r['sha256']}/{r['filename']}")}


def review_curated(base, tree):
    before,after=blobs(base),blobs(tree)
    require(len(withdrawn())==36 and before.keys()-after.keys()==withdrawn(), 'Unexpected Pages retirements')
    require(not ((RETIRED|withdrawn()) & after.keys()), 'Withdrawn content in the reviewed tree')
    for name in ('downloads/roto-mod-compiler.exe','updates/latest.json','downloads/1989.26.6.apk','CNAME'):
        require(before[name]['sha']==after[name]['sha'], 'Changed a protected historical input')


def review_download(base, tree):
    """No new content: reverse ONLY the edition/PR strings and verify every previous blob."""
    import base64
    before, after = blobs(base), blobs(tree)
    require(before.keys() == after.keys() and not (after.keys() & (RETIRED | withdrawn())), 'Unexpected path in download-only update')
    changed = {n for n in after if before[n]['sha'] != after[n]['sha']}
    html = {n for n in after if n == '404.html' or n == 'index.html' or n.endswith('/index.html')}
    require(changed == html | {'app.js','web/src/downloads.js','web/package.json'} and len(html) == 33,
            'Expected only the shell revision, APK link and their two build inputs')
    require(all(before[n]['mode'] == after[n]['mode'] for n in after), 'File mode changed')
    def oid(b):return hashlib.sha1(f'blob {len(b)}\0'.encode() + b).hexdigest()
    def read(n):
        entry = after[n]
        require(0 < entry['size'] < 2500000, 'Unexpected Pages blob size: ' + n)
        obj = api('git/blobs/' + entry['sha'])
        require(obj['sha'] == entry['sha'] and obj['encoding'] == 'base64' and obj['size'] == entry['size'], 'Wrong Pages blob')
        data = base64.b64decode(''.join(obj['content'].split()), validate=True)
        require(len(data) == obj['size'] and oid(data) == entry['sha'], 'Unexpected Pages response')
        return data
    app = read('app.js'); previous = app.replace(b'26.19',b'26.18')
    bundle = lambda data:hashlib.sha256(data).hexdigest()[:16].encode()
    for n in sorted(changed):
        data = app if n == 'app.js' else read(n)
        if n in html:
            old = data.replace(bundle(app),bundle(previous)).replace(b'PR #22',b'PR #21')
            old = old.replace(b'data-player-edition>26.19',b'data-player-edition>26.18').replace(b'1989-player-v26.19/',b'1989-player-v26.18/')
        elif n == 'web/package.json':
            old = data.replace(b'"sitePullRequest": 22',b'"sitePullRequest": 21')
        else:
            require(data.count(b'26.19') == 2, 'Unexpected player source')
            old = data.replace(b'26.19',b'26.18')
        require((before[n]['sha'],after[n]['sha']) == (oid(old),oid(data)), 'Unexpected download update: ' + n)
    require(b'1989-player-v26.19/1989.apk' in read('downloads/android/index.html'), 'Missing stable APK in the static page')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def live(merge, tree, curated=False):
    files = blobs(tree)
    absent=RETIRED|withdrawn() if curated else RETIRED
    missing_routes={n.removesuffix('index.html') for n in absent}
    require(not (absent & files.keys()), 'Retired content in reviewed tree')
    # Read what Pages actually serves. Do not use the GitHub contents API to read
    # the guide: it can omit inline content over 1 MiB. No token in public requests.
    routes = {'': 'index.html', 'mods/': 'mods/index.html', 'guide/': 'guide/index.html',
              'downloads/compiler/':'downloads/compiler/index.html', 'downloads/android/': 'downloads/android/index.html', 'app.js':'app.js', 'catalogue.json':'catalogue.json'}
    routes.update({n:n for n in files if n.startswith('packs/') or n.startswith('art/') or n in
                   ('guide/1989-guide.txt','guide/ai/author-prompt.txt','guide/authoring/offline-guide.txt')})
    routes.update({n[:-len('index.html')]:n for n in files if n.startswith('mods/') and n.endswith('/index.html')})
    book = hashlib.sha256((ROOT/'1989/deliverables/guide/1989-guide.txt').read_bytes()).hexdigest()
    packs = {n:n.split('/')[1] for n in routes if n.startswith('packs/')}
    count=8 if curated else 17
    require(len(packs) == count, 'Unexpected pack count')
    digests = {**packs, **{n:book for n in routes if n.endswith('.txt')}}
    http = build_opener(NoRedirect())
    deadline, last = time.monotonic() + 540, 'Awaiting Pages'
    while time.monotonic() < deadline:
        build = api('pages/builds/latest')
        require(not (build['commit'] == merge and build['status'] in ('errored','error','failed')), 'Pages build failed')
        if (build['commit'],build['status']) == (merge,'built'):
            try:
                for route, name in routes.items():
                    size = files[name]['size']
                    require(0 < size <= 2500000, 'Invalid asset size')
                    with http.open(Request(SITE + route, headers={'Cache-Control':'no-cache'}), timeout=15) as r:
                        data = r.read(size + 1)
                    oid = hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()
                    require(len(data) == size and oid == files[name]['sha'], 'Stale public route: ' + route)
                    if route in digests:
                        require(hashlib.sha256(data).hexdigest() == digests[route], 'Wrong download: ' + route)
                    if route == 'catalogue.json':
                        feed = json.loads(data)
                        require(len(feed['siteFiles']) == count and {v.lstrip('/') for v in feed['siteFiles'].values()} == packs.keys()
                                and not feed['preview'], 'Unexpected public download list')
                for route in sorted(missing_routes):
                    try:
                        with http.open(SITE + route, timeout=15):
                            raise ValueError('Retired URL is still served: ' + route)
                    except HTTPError as e:
                        if e.code != 404:
                            raise
                print(f'::notice title=Published collection::{merge}: {len(routes)} live paths matched the reviewed Git tree, '
                      f'including all {count} pack digests and three complete guide downloads; all {len(missing_routes)} withdrawn URLs returned 404.')
                return
            except (TimeoutError, URLError, ValueError) as e:
                last = str(e)[:300]
        time.sleep(8)
    raise RuntimeError('Public collection not confirmed: ' + last)
