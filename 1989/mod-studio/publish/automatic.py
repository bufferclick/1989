"""Version-bump release automation. Selection and verification need only read access.

A push to this working branch builds the player and clock comparison independently.
Wait for *those* runs on the exact release-request commit. Never use a recent green
run from another commit. No signing secrets, branch writes, uploads or tag creation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

from feature_evidence import checks_for, check_selection
from release import BRANCH, REPO, api, check, check_player_proof, check_budget_proof
from select_stable import RESULTS, prep
from upgrade_pair import HERE, edition_code, pair

WORKFLOWS = {name: f'.github/workflows/1989-{name}.yml' for name in ('mod-studio', 'intro-restart')}
LIMIT = 128 * 1024


def identity():
    sha = os.environ['GITHUB_SHA']
    check(re.fullmatch(r'[a-f0-9]{40}', sha) and os.environ['GITHUB_REPOSITORY'] == REPO and
          os.environ['GITHUB_REF'] == 'refs/heads/' + BRANCH and os.environ['RUNNER_ENVIRONMENT'] == 'github-hosted',
          'Expected a hosted release on the player branch')
    return sha


def runs_for(rows, sha, workflows=None):
    found = {}
    for name, workflow in (workflows or WORKFLOWS).items():
        hits = [r for r in rows if r['path'] == workflow and r['head_sha'] == sha and r['head_branch'] == BRANCH
                and r['head_repository']['full_name'] == REPO and r['event'] == 'push']
        check(len(hits) <= 1, 'Ambiguous player check: ' + name)
        if hits:
            found[name] = hits[0]['id']
    return found


def previous_record(edition):
    tags = [v['ref'][len('refs/tags/1989-player-v'):] for v in api('git/matching-refs/tags/1989-player-v')
            if re.fullmatch(r'refs/tags/1989-player-v\d{2}\.[1-9]\d{0,2}', v['ref'])]
    check(tags and max(tags, key=edition_code) == edition, 'The configured predecessor is not the newest public stable player')
    return issued_record(edition)


def issued_record(edition):
    edition_code(edition)
    tag = '1989-player-v' + edition
    release = api('releases/tags/' + tag)
    check(release['tag_name'] == tag and not release['draft'] and not release['prerelease'], 'Not a public stable predecessor')
    assets = {a['name']: a for a in release['assets'] if a['state'] == 'uploaded'}
    path = RESULTS / ('v'+edition) / 'record.json'
    if path.is_file():
        raw = path.read_bytes()
    else:
        # Editions issued by this workflow carry the original, small public device
        # record, so the next bump does not depend on checking a receipt into Git.
        a = assets['tested-player.json']
        check(0 < a['size'] <= LIMIT and a['browser_download_url'] ==
              f'https://github.com/{REPO}/releases/download/{tag}/tested-player.json', 'Unexpected prior device record')
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(['gh','release','download',tag,'-R',REPO,'-p','tested-player.json','-D',folder],check=True)
            raw = (Path(folder)/'tested-player.json').read_bytes()
        check(len(raw) == a['size'] and a['digest'] == 'sha256:'+hashlib.sha256(raw).hexdigest(), 'Prior device record differs')
    record = json.loads(raw); m = record['manager']; apk = assets['1989.apk']
    check_player_proof(record)
    check((m['package'],m['versionName'],m['versionCode'],m['bytes'],'sha256:'+m['sha256']) ==
          ('app.buffer.n1989.player',edition,edition_code(edition),apk['size'],apk['digest']), 'Wrong predecessor APK')
    return raw


def restore_record(edition):
    """Rehydrate an issued device record before staged or public upgrade tests."""
    raw = issued_record(edition)
    path = RESULTS / ('v'+edition) / 'record.json'
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)


def request(before, sha, edition):
    # Retry a failed, never-issued edition without a dummy version change. A stale
    # ticket cannot reuse green runs or turn an unrelated edit into a release.
    version_path = '1989/mod-studio/version.txt'
    def version_at(commit):
        check(re.fullmatch('[0-9a-f]{40}', commit), 'Invalid request commit')
        return subprocess.check_output(['git','show',commit+':'+version_path],text=True).strip()
    old = version_at(before)
    if edition_code(old) < edition_code(edition): return
    ticket = json.loads((HERE/'retry.json').read_bytes()); run = ticket['retryOf']
    check(old == edition == ticket['edition'] and type(run) is int and run > 0, 'Not a request for this edition')
    failed = api(f'actions/runs/{run}'); src = failed['head_sha']
    check(failed['path'] == '.github/workflows/1989-auto-player-release.yml' and failed['event'] == 'push' and
          failed['conclusion'] == 'failure' and failed['head_branch'] == BRANCH and failed['head_repository']['full_name'] == REPO and
          src != sha and version_at(src) == edition, 'Expected the failed automatic request for this edition')
    subprocess.run(['git','merge-base','--is-ancestor',src,sha],check=True)


def required_workflows(edition):
    required=dict(WORKFLOWS)
    if edition_code(edition)>=26018:required.update({k:f'.github/workflows/1989-{k}.yml' for k in checks_for(edition)})
    # Two prior 26.22 cold budget trials stopped after different package updates.
    # Require the full independent rehearsal as well as the shipping player's
    # four takes. The rehearsal can block selection; it cannot supply an APK.
    if edition_code(edition)>=26022:required['budget-comparison']='.github/workflows/1989-budget-comparison.yml'
    if edition_code(edition)>=26022:required['older-signing']='.github/workflows/1989-older-signing.yml'
    return required


def select(folder):
    sha = identity(); previous, edition = pair()
    request(json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_bytes())['before'],sha,edition)
    prior = previous_record(previous)
    required=required_workflows(edition)
    deadline = time.monotonic() + 180
    while True:
        runs = runs_for(api(f'actions/runs?head_sha={sha}&event=push&per_page=100')['workflow_runs'], sha,required)
        if runs.keys() == required.keys(): break
        check(time.monotonic() < deadline, 'Missing device or clock workflow for the version bump')
        time.sleep(10)
    pending = set(runs.values()); deadline = time.monotonic() + 86 * 60
    print('Waiting for ' + ', '.join(f'https://github.com/{REPO}/actions/runs/{n}' for n in sorted(pending)), flush=True)
    while pending:
        for run in tuple(pending):
            state = api(f'actions/runs/{run}')
            if state['status'] != 'completed': continue
            check(state['conclusion'] == 'success', f'Required check did not pass: https://github.com/{REPO}/actions/runs/{run}')
            pending.remove(run)
        if pending:
            check(time.monotonic() < deadline, 'Device or clock check exceeded the release window')
            time.sleep(30)
    check(api('git/ref/heads/'+BRANCH)['object']['sha'] == sha, 'Release request superseded; select a new handoff')
    prep(runs['mod-studio'], runs['intro-restart'], folder, prior=prior)
    (folder/'previous-record.json').write_bytes(prior)


def apply(folder):
    sha = identity(); old, new = pair()
    # Downloaded JSON goes only into explicitly named receipt paths (never an
    # arbitrary artifact-supplied path). The writer independently re-reads the APK.
    def read(name):
        path = folder/name
        check(not path.is_symlink() and path.is_file() and 0 < path.stat().st_size <= LIMIT, 'Invalid '+name)
        return path.read_bytes()
    receipt = json.loads(read('edition.json')); prov = json.loads(read('provenance.json')); raw = read('record.json')
    record = json.loads(raw); prior = read('previous-record.json')
    check(prov['source'] == receipt['source'] == record['source'] == sha and prov['run'] == receipt['run'] == record['run'] and
          prov['artifact'] == receipt['artifact'] and prov['clockComparison'] == receipt['clockComparison'] and
          prov['sha256']['record.json'] == hashlib.sha256(raw).hexdigest() and receipt['tag'] == '1989-player-v'+new and
          receipt['channel'] == 'stable' and receipt['apkSha256'] == record['manager']['sha256'] and
          record['manager']['versionName'] == new and json.loads(prior)['manager']['versionName'] == old,
          'Selection is not bound to this edition and commit')
    dest = RESULTS/('v'+new); dest.mkdir(parents=True,exist_ok=True)
    names=['record.json','provenance.json','clocks.json','release-selector.json']
    if edition_code(new)>=26017:
        check_budget_proof(json.loads(read('benchmark.json')),record['manager'],sha,record['run'])
        names.append('benchmark.json')
    if edition_code(new)>=26018:
        check_selection(json.loads(read('new-features.json')),sha,new)
        names.append('new-features.json')
    for name in names:
        (dest/name).write_bytes(read(name))
    dest = RESULTS/('v'+old); dest.mkdir(parents=True,exist_ok=True)
    if (dest/'record.json').exists(): check((dest/'record.json').read_bytes() == prior,'Prior record was replaced')
    else: (dest/'record.json').write_bytes(prior)
    (HERE/'edition.json').write_bytes(read('edition.json'))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=('select','apply'));p.add_argument('folder',type=Path)
    args=p.parse_args();{'select':select,'apply':apply}[args.operation](args.folder)
