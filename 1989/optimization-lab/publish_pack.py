"""Publish only the separate, tested GO pack after a verified public 26.16 → 26.17 update.
Never issue a player, compiler, private key or modded game, and never replace a tag or asset.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'1989/mod-studio/publish'), str(ROOT/'1989roto/tools')]
from catalogue import release as catalogue_row
from release import BRANCH, REPO, api, build_outputs, check_budget_proof, require_public_repository
from run_evidence import outputs

VERSION, PREVIOUS = '26.17', '26.16'
TAG = 'roto-mods-' + VERSION
PACK = ROOT/'1989/mods/GrannyOptimized.roto'
RESULTS = ROOT/'1989/checks/results/mod-studio'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify_update(record, previous, signalled):
    manager = record['manager']
    require(signalled['automaticDownload'] is True and signalled['androidConsent'] is True and
            (signalled['package'], signalled['previousVersion'], signalled['version'], signalled['versionCode']) ==
            ('app.buffer.n1989.player', PREVIOUS, VERSION, 26017) and
            (signalled['previous'], signalled['installed']) == (previous['sha256'], manager['sha256']) and
            manager['package'] == previous['package'] == signalled['package'] and
            (manager['versionName'], previous['versionName']) == (VERSION, PREVIOUS) and
            len(manager['signerSha256']) == 1 and manager['signerSha256'] == previous['signerSha256'],
            'No matching same-key production update from the public predecessor')


def uploaded(release, tag, name, size, sha):
    url = f'https://github.com/{REPO}/releases/download/{tag}/{name}'
    matches = [a for a in release['assets'] if a['name'] == name]
    require(release['draft'] is False and release['prerelease'] is False and release['tag_name'] == tag and
            len(matches) == 1 and (matches[0]['state'], matches[0]['browser_download_url'],
            matches[0]['size'], matches[0]['digest']) == ('uploaded', url, size, 'sha256:' + sha),
            'No matching public asset: ' + name)
    return url


def publish():
    require((os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_REF'], os.environ['RUNNER_ENVIRONMENT']) ==
            (REPO, 'refs/heads/' + BRANCH, 'github-hosted'), 'Unexpected publisher')
    require_public_repository()
    folder = RESULTS / ('v' + VERSION)
    read = lambda path: json.loads(path.read_bytes())
    record = read(folder/'record.json'); manager = record['manager']; benchmark = read(folder/'benchmark.json')
    check_budget_proof(benchmark, manager, record['source'], record['run'])
    # A local JSON with the correct APK digest is not proof that these particular mod bytes ran.
    device_route = f"actions/runs/{record['run']}"; device = api(device_route)
    require((device['conclusion'], device['head_sha'], device['head_branch'], device['head_repository']['full_name'], device['path']) ==
            ('success', record['source'], BRANCH, REPO, '.github/workflows/1989-mod-studio.yml'), 'Wrong player test')
    tested, _ = outputs(api, device_route, device, *build_outputs(VERSION))
    measured = api(f"check-runs/{tested['rooms / budget']['id']}/annotations?per_page=100")
    require([json.loads(n['message']) for n in measured if n['title'] == 'GrannyOptimized benchmark'] == [benchmark],
            'Pack was not measured by the actual stable-player job')
    receipt = read(folder/'public-update.json'); route = f"actions/runs/{receipt['run']}"; workflow = api(route)
    require(workflow['path'] in ('.github/workflows/1989-auto-player-release.yml', '.github/workflows/1989-phone-release.yml') and
            workflow['head_repository']['full_name'] == REPO and workflow['head_branch'] == BRANCH and
            workflow['event'] == 'push' and workflow['conclusion'] == 'success', 'Production workflow did not pass')
    jobs = api(route + '/jobs')['jobs']
    require(any(j['id'] == receipt['job'] and j['name'].endswith(' / public-update') and j['conclusion'] == 'success'
                for j in jobs), 'Wrong production phone check')
    notes = api(f"check-runs/{receipt['job']}/annotations?per_page=100")
    observed, = [json.loads(n['message']) for n in notes if n['title'] == 'Live stable player update']
    require(receipt['result'] == observed, 'Production observation changed')
    verify_update(record, read(RESULTS/('v' + PREVIOUS)/'record.json')['manager'], observed)
    stable = '1989-player-v' + VERSION
    require(api('git/ref/tags/' + stable)['object']['sha'] == workflow['head_sha'], 'Unexpected public player tag target')
    player_release = api('releases/tags/' + stable)
    uploaded(player_release, stable, '1989.apk', manager['bytes'], manager['sha256'])
    proof = (folder/'record.json').read_bytes()
    uploaded(player_release, stable, 'tested-player.json', len(proof), hashlib.sha256(proof).hexdigest())
    row = catalogue_row(PACK, tag=TAG) | {'requiresPlayer': VERSION}
    require((row['id'], row['version'], row['bundleId'], row['sha256']) == ('buffer.granny-optimized', '1.0',
            '86bf0f8c-f696-418f-9223-5fd033a7d70b', benchmark['pack']), 'Pack differs from tested profile')
    target = os.environ['GITHUB_SHA']
    subprocess.run(['git', 'merge-base', '--is-ancestor', workflow['head_sha'], target], check=True)
    require(api('git/ref/heads/' + BRANCH)['object']['sha'] == target, 'Superseded mod release request')
    require(not any(r['ref'] == 'refs/tags/' + TAG for r in api('git/matching-refs/tags/' + TAG)),
            'Pack tag already exists; refusing replacement')
    text = (f'Separate optional mod for **1989 player {VERSION}+** and Granny: Legacy Mobile 1.3.3. '
            'In 1989 choose Add mod → Choose .roto files → Sign Granny. Confirm Android’s install or update. '
            'Turn the mod off and sign again to restore stock graphics. No game, player or compiler is included.\n\n'
            'GO reduces rendering work at the cost of some texture and geometry detail. It does not unlock FPS. '
            'No handset temperature or physical touch-latency improvement has been established. '
            f'[Four matched Performance Stats runs](https://github.com/{REPO}/actions/runs/{record["run"]}).')
    subprocess.run(['gh', 'release', 'create', TAG, str(PACK), '--repo', REPO, '--target', target, '--latest=false',
                    '--title', 'GrannyOptimized 1.0 · optional Android mod', '--notes', text], check=True)
    published = api('releases/tags/' + TAG)
    require(len(published['assets']) == 1 and api('git/ref/tags/' + TAG)['object']['sha'] == target,
            'Unexpected mod release assets or target')
    url = uploaded(published, TAG, PACK.name, row['bytes'], row['sha256'])
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)/PACK.name
        subprocess.run(['curl', '--fail', '--silent', '--show-error', '--location', '--proto', '=https', '--proto-redir', '=https',
                        '--max-filesize', str(row['bytes']), '--max-time', '60', '--retry', '2', '-o', dest, url], check=True)
        require(dest.read_bytes() == PACK.read_bytes(), 'Anonymous mod download differs from the tested pack')
    print('::notice title=Verified standalone GrannyOptimized::' + json.dumps(row), flush=True)


if __name__ == '__main__':
    publish()
