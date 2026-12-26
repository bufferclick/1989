"""Read back the immutable collection approved for companion PR 19. No publishing credential."""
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


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def live(merge, tree):
    files = blobs(tree)
    require(not (RETIRED & files.keys()), 'Retired content in reviewed tree')
    # Read what Pages actually serves. Do not use the GitHub contents API to read
    # the guide: it can omit inline content over 1 MiB. No token in public requests.
    routes = {'': 'index.html', 'mods/': 'mods/index.html', 'guide/': 'guide/index.html',
              'downloads/android/': 'downloads/android/index.html', 'app.js':'app.js', 'catalogue.json':'catalogue.json'}
    routes.update({n:n for n in files if n.startswith('packs/') or n.startswith('art/') or n in
                   ('guide/1989-guide.txt','guide/ai/author-prompt.txt','guide/authoring/offline-guide.txt')})
    routes.update({n[:-len('index.html')]:n for n in files if n.startswith('mods/') and n.endswith('/index.html')})
    book = hashlib.sha256((ROOT/'1989/deliverables/guide/1989-guide.txt').read_bytes()).hexdigest()
    packs = {n:n.split('/')[1] for n in routes if n.startswith('packs/')}
    require(len(packs) == 17, 'Expected all 17 pack files')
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
                        require(len(feed['siteFiles']) == 17 and {v.lstrip('/') for v in feed['siteFiles'].values()} == packs.keys()
                                and not feed['preview'], 'Unexpected public download list')
                for route in ('mods/pocket-menu/', 'art/pocket-menu.svg'):
                    try:
                        with http.open(SITE + route, timeout=15):
                            raise ValueError('Retired URL is still served: ' + route)
                    except HTTPError as e:
                        if e.code != 404:
                            raise
                print(f'::notice title=Published collection::{merge}: {len(routes)} live paths matched the reviewed Git tree, '
                      'including all 17 pack digests and three complete guide downloads; retired page and artwork returned 404.')
                return
            except (TimeoutError, URLError, ValueError) as e:
                last = str(e)[:300]
        time.sleep(8)
    raise RuntimeError('Public collection not confirmed: ' + last)
