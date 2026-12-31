"""Follow the text-only link as an anonymous visitor, including when JavaScript is off."""
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from deploy_pr6 import live_bytes

RESULT = Path(__file__).resolve().parents[1]/'checks/results/mod-studio/v26.22'


class ApkLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.caption = []
        self.stable = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            a = dict(attrs)
            if 'data-caption-apk' in a: self.caption.append(a.get('href'))
            if 'data-player-apk' in a: self.stable.append(a.get('href'))


def check(html):
    links = ApkLinks(); links.feed(html.decode())
    snapshot = json.loads((RESULT/'caption-snapshot.json').read_bytes())['apk']
    stable = json.loads((RESULT/'delivery.json').read_bytes())['assets']['1989.apk']
    if links.caption != [snapshot['browser_download_url']] or links.stable != [stable['browser_download_url']]:
        raise ValueError('Static snapshot and numbered stable downloads must be distinct and match the issued releases')
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)/'1989.apk'
        for url, asset in [(links.caption[0], snapshot), (links.stable[0], stable)]:
            subprocess.run(['curl', '-fsSL', '--proto', '=https', '--proto-redir', '=https', '--retry', '2',
                            '--max-time', '90', '--max-filesize', str(asset['size']), '-o', target, url], check=True)
            if target.stat().st_size != asset['size'] or 'sha256:'+sha256(target.read_bytes()).hexdigest() != asset['digest']:
                raise ValueError('Public APK differs from its publication receipt')
            print(f'::notice title=Verified Android page download::{url} · {asset["size"]} bytes · {asset["digest"]}')


def live(merge, files):
    import time
    from deploy_pr6 import api, require
    from hashlib import sha1
    routes = {'': 'index.html', 'downloads/android/': 'downloads/android/index.html', 'app.js': 'app.js'}
    deadline = time.monotonic() + 540
    while time.monotonic() < deadline:
        build = api('pages/builds/latest')
        if build['commit'] == merge:
            require(build['status'] not in ('errored', 'error', 'failed'), 'Pages failed to build the merge')
            if build['status'] == 'built':
                try:
                    pages = {r: live_bytes(r) for r in routes}
                except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                    pages = {}
                if pages and all(sha1(f'blob {len(b)}\0'.encode()+b).hexdigest() == files[routes[r]] for r,b in pages.items()):
                    check(pages['downloads/android/'])
                    print(f'::notice title=Verified live Android page::https://1989.ro.to/downloads/android/ · {merge} · both static links downloaded and verified')
                    return
        time.sleep(8)
    raise ValueError('Pages did not serve the reviewed Android download')


if __name__ == '__main__':
    check(Path(sys.argv[1]).read_bytes())
