"""Build a download-only Site Care kit from the audited Pages tree, not the development catalogue."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# Only these three source deltas belong to this download review. In particular,
# the development tree also retires a listing that still exists on Pages.
LOCAL_BASE = '20d52212ff9aa087e5b282a31b96c07e4e3420fa'
SOURCES = {'web/build.mjs', 'web/src/downloads.js', 'web/package.json'}


def prepare(site):
    audit = json.loads((HERE/'inventory.json').read_bytes())
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=site)
    if git('rev-parse', 'HEAD').decode().strip() != audit['commit'] or git('diff', 'HEAD', '--name-only'):
        raise ValueError('Expected a clean checkout of the audited Pages revision')
    patch = subprocess.check_output(['git', 'diff', '--relative=1989roto/', LOCAL_BASE, 'HEAD', '--',
                                     *('1989roto/'+n for n in sorted(SOURCES))], cwd=ROOT)
    subprocess.run(['git', 'apply', '--whitespace=error', '-'], input=patch, cwd=site, check=True)
    subprocess.run(['node', 'web/build.mjs', '--release'], cwd=site, check=True)
    html = {n for n in audit['files'] if n in ('404.html', 'index.html') or n.endswith('/index.html')}
    allowed = html | SOURCES | {'app.js'}
    changed = set(git('diff', 'HEAD', '--name-only').decode().splitlines())
    if changed != allowed:
        raise ValueError('Unexpected download review paths: '+str(sorted(changed ^ allowed)))
    files = {n: (site/n).read_bytes() for n in sorted(allowed)}
    guards = ('CNAME', 'catalogue.json', 'updates/latest.json', 'downloads/roto-mod-compiler.exe',
              'downloads/1989.26.6.apk', 'database.rules.json')
    manifest = dict(files={n: hashlib.sha256(b).hexdigest() for n,b in files.items()},
                    guard={n: audit['files'][n] for n in guards}, retire=[])
    with zipfile.ZipFile(HERE/'payload.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items(): z.writestr(n, b)
        z.writestr('manifest.json', json.dumps(manifest, sort_keys=True))
    print(f'Packed {len(changed)} reviewed paths. No changes to packs, catalogue, account services or historical feeds.')


if __name__ == '__main__':
    prepare(Path(sys.argv[1]).resolve())
