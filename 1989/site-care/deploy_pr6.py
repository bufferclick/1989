"""Read-only preflight and post-deploy checks for the owner's explicitly requested Pages merge.
This program never receives the publishing credential and cannot choose another PR, host, or branch.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path

REPO = 'bufferclick/1989roto'
SOURCE = 'bufferclick/1989'
BRANCH = 'arena/8537d727-captest'
BASE = '8e71a84dcb589074736454b3c9ac924fa777580f'
HEAD = '4400d0aa15dd0351812a712faf322524f8fc8444'
TREE = '72fa353f15dee04a8b727f3f0aa78e15d0af472e'
TICKET = '.github/website-deploy.txt'
REQUEST = f'MERGE {REPO} PR 6 {HEAD}\n'
SITE = 'https://1989.ro.to/'
PATHS = {'account/index.html', 'admin/index.html', 'app.js', 'index.html', 'mods/index.html',
         'web/build.mjs', 'web/check/board-browser.mjs', 'web/home.html', 'web/package.json',
         'web/src/app.js', 'web/src/downloads.js'}
ROUTES = {'': 'index.html', 'mods/': 'mods/index.html', 'account/': 'account/index.html',
          'admin/': 'admin/index.html', 'app.js': 'app.js'}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def api(path, repo=REPO):
    return json.loads(subprocess.check_output(['gh', 'api', f'repos/{repo}/{path}'], timeout=30))


def git(*args):
    return subprocess.check_output(['git', *args], timeout=10)


def ticket():
    sha = os.environ['GITHUB_SHA']
    require(os.environ.get('GITHUB_REPOSITORY') == SOURCE and
            os.environ.get('GITHUB_REF') == 'refs/heads/' + BRANCH and
            os.environ.get('GITHUB_EVENT_NAME') == 'push' and
            os.environ.get('GITHUB_ACTOR_ID') == '266074872' and
            os.environ.get('GITHUB_RUN_ATTEMPT') == '1', 'Only a fresh owner push can authorize this merge')
    before = os.environ['BEFORE']
    require(re.fullmatch('[0-9a-f]{40}', sha) and re.fullmatch('[0-9a-f]{40}', before), 'Bad commit id')
    require(git('rev-list', '-1', '--parents', 'HEAD').split() == [sha.encode(), before.encode()] and
            git('diff', '--name-only', '--no-renames', '-z', before, sha) == TICKET.encode()+b'\0' and
            git('ls-tree', sha, '--', TICKET).startswith(b'100644 blob ') and
            git('show', f'{sha}:{TICKET}') == REQUEST.encode(), 'Expected a separate, exact one-file deploy ticket')
    require(api('git/ref/heads/'+BRANCH, SOURCE)['object']['sha'] == sha, 'Deployment approval superseded')


def site_settings():
    p = api('pages')
    require(p['source'] == {'branch':'main', 'path':'/'} and p['cname'] == '1989.ro.to' and
            p['html_url'] == SITE and p['https_enforced'], 'Unexpected Pages destination')


def preflight():
    pr = api('pulls/6')
    require(pr['state'] == 'open' and not pr['draft'] and not pr['merged'] and
            (pr['base']['ref'],pr['base']['repo']['full_name'],pr['base']['sha']) == ('main',REPO,BASE) and
            (pr['head']['ref'],pr['head']['repo']['full_name'],pr['head']['sha']) == (BRANCH,REPO,HEAD),
            'PR #6 no longer matches the reviewed source and target')
    require(api('git/ref/heads/main')['object']['sha'] == BASE, 'Website main changed')
    c = api('git/commits/'+HEAD)
    require(c['tree']['sha'] == TREE and [p['sha'] for p in c['parents']] == [BASE], 'Review commit changed')
    files = api('pulls/6/files?per_page=100')
    require(len(files) == len(PATHS) and {f['filename'] for f in files} == PATHS and
            all(f['status'] in ('added','modified') for f in files), 'Unexpected website diff')
    for f in files:
        name = f['filename']
        if name.startswith('web/'):
            require(git('hash-object', '1989roto/'+name).decode().strip() == f['sha'], 'Source mismatch: '+name)
    site_settings()
    print('Reviewed exact PR #6, main:/, 11 site paths; no account rules, downloads or other PRs changed.')


def live_bytes(route):
    # No cookies, custom access headers, GitHub token or cross-origin redirect. This is a public health check.
    return subprocess.check_output(['curl','--fail','--silent','--show-error','--proto','=https',
                                    '--connect-timeout','5','--max-time','15','--max-filesize','650000',
                                    '-H','Cache-Control: no-cache',SITE + route], timeout=18)


def verify():
    pr = api('pulls/6'); merge = pr['merge_commit_sha']
    require(pr['merged'] and pr['head']['sha'] == HEAD and re.fullmatch('[0-9a-f]{40}',merge or ''), 'PR #6 not merged')
    c = api('git/commits/'+merge)
    require(c['tree']['sha'] == TREE and [p['sha'] for p in c['parents']] == [BASE,HEAD], 'Unexpected merged tree')
    site_settings()
    expected = {}
    for route, name in ROUTES.items():
        obj = api('contents/'+name+'?ref='+merge)
        require(obj['type']=='file' and obj['encoding']=='base64' and obj['size']<650000, 'Unexpected file: '+name)
        expected[route] = hashlib.sha256(base64.b64decode(obj['content'])).hexdigest()
    end = time.monotonic() + 570; status = 'waiting for Pages'
    while time.monotonic() < end:
        build = api('pages/builds/latest')
        if build['commit'] == merge:
            require(build['status'] not in ('errored','error','failed'), 'Pages failed to build the merge')
            if build['status'] == 'built':
                try:
                    seen = {route:hashlib.sha256(live_bytes(route)).hexdigest() for route in ROUTES}
                    stale = [SITE+p for p in ROUTES if seen[p] != expected[p]]
                    if not stale:
                        print(f'::notice title=Verified live Pages deployment::{SITE} PR #6 {merge} · five public routes match the merged bytes',flush=True)
                        return
                    status='Stale public bytes: '+', '.join(stale)
                except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
                    status='Pages built; custom-domain readback unavailable'
        print(status,flush=True);time.sleep(10)
    raise RuntimeError(status)


if __name__ == '__main__':
    parser = argparse.ArgumentParser();parser.add_argument('check',choices=['ticket','preview','live']);args=parser.parse_args()
    if args.check=='live':verify()
    else:
        if args.check=='ticket':ticket()
        preflight()
