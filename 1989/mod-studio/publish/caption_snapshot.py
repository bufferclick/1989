"""Publish the requested d973b7d player as a manual download, never as an OTA.

The tag identifies the APK's source (not this publication commit). No arbitrary
inputs, rebuild, signing secret, game APK, fixture, latest.json or asset replacement.
"""
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

from feature_evidence import observed
from public_issue import BUILDER, PACKAGE, checked_members, check_public, check_source, verify_android
from release import (BRANCH, HERE, NAME, REPO, api, check, check_player_proof,
                     check_standalone_player, gh, require_public_repository, sha)

SOURCE = 'd973b7dfca3626e8b2c7e1b708c07bc27d07ceda'
EDITION = '26.22'
TAG = f'1989-player-snapshot-{EDITION}-{SOURCE[:7]}'  # not an updater tag: 1989-player-vYY.N
BUILD, BUILD_JOB = 53013986767, 164150483866
BOOT, BOOT_JOB = 53013986938, 164150483805
ARTIFACT = 18352886019
ARCHIVE_SHA = '14ee4c3bec0d7fcf69e22cece894f35665021d7c9c73a8304f00359ae2f1bf93'
APK_SHA = '0e717dad0eb1843323d40de41ac342c7ffaae9a2c154f082d943c6e108ce6745'


def notice(job, title):
    row, = [json.loads(a['message']) for a in api(f'check-runs/{job}/annotations?per_page=100')
            if a['annotation_level'] == 'notice' and a['title'] == title]
    return row


def evidence():
    build = api(f'actions/runs/{BUILD}'); check_source(build, BUILDER, SOURCE)
    boot = api(f'actions/runs/{BOOT}'); check_source(boot, '.github/workflows/1989-boot-check.yml', SOURCE)
    job = api(f'actions/jobs/{BUILD_JOB}'); capture = api(f'actions/jobs/{BOOT_JOB}')
    check((job['run_id'], job['head_sha'], job['name'], job['conclusion']) == (BUILD, SOURCE, 'build', 'failure') and
          (capture['run_id'], capture['head_sha'], capture['name'], capture['conclusion'], boot['conclusion']) ==
          (BOOT, SOURCE, 'startup', 'success', 'success'), 'Not the disclosed build and cold-launch checks')
    steps = {s['name']: s['conclusion'] for s in job['steps']}
    for name in ('Sign the permanent player with its retained release identity (no fallback)',
                 'Update the public populated Stats game and play from the installer',
                 'Build, sign and export from the actual manager; install and compare both games'):
        check(steps.get(name) == 'success', 'Production check did not pass: '+name)
    check([k for k,v in steps.items() if v == 'failure'] == ['Retain a populated public save across both in-place updates'],
          'Build failure differs from the snapshot notes')
    caption = notice(BOOT_JOB, 'Boot comparison')
    check((caption['source'], caption['run'], caption['edition'], caption['loadingPresentation']) ==
          (SOURCE, BOOT, EDITION, 'caption-only'), 'Not the requested caption test')
    observed('boot-check', caption)
    stats = notice(BUILD_JOB, 'Observed player to game update')
    check((stats['source'], stats['run'], stats['edition'], stats['newPlayer']) ==
          (SOURCE, BUILD, EDITION, APK_SHA), 'Not the player used on Android')
    return stats['after']['hostSha256']


def player():
    host = evidence()
    a = api(f'actions/artifacts/{ARTIFACT}')
    check((a['name'], a['workflow_run']['id'], a['workflow_run']['head_sha'], a['digest']) ==
          ('mod-studio-output', BUILD, SOURCE, 'sha256:'+ARCHIVE_SHA) and not a['expired'] and
          0 < a['size_in_bytes'] <= 64*1024**2, 'Wrong production artifact')
    raw = subprocess.check_output(['gh', 'api', f'repos/{REPO}/actions/artifacts/{ARTIFACT}/zip'])
    check(len(raw) == a['size_in_bytes'] and sha(raw) == ARCHIVE_SHA, 'Archive digest mismatch')
    apk, proof = checked_members(raw); record = json.loads(proof); m = record['manager']
    # Use the signer from the actual public stable feed. Same package and code,
    # different bytes. A passing cold-launch fixture is never an installable input.
    stable_bytes = (HERE.parents[1]/'checks/results/mod-studio/v26.22/latest.json').read_bytes()
    asset, = [a for a in api('releases/tags/1989-player-v26.22')['assets'] if a['name'] == 'latest.json']
    check(asset['digest'] == 'sha256:'+sha(stable_bytes), 'Stable signer record changed')
    stable = json.loads(stable_bytes); signer = stable['signerSha256']
    check((record['source'], record['run'], m['package'], m['versionName'], m['versionCode'], m['signerSha256']) ==
          (SOURCE, BUILD, PACKAGE, EDITION, 26022, [signer]) and m['bytes'] == len(apk) and
          m['sha256'] == record['sha256'][NAME] == sha(apk) == APK_SHA != stable['sha256'], 'Wrong player APK')
    check_player_proof(record); check_standalone_player(apk, requires_visual=True)
    with zipfile.ZipFile(io.BytesIO(apk)) as z:
        check(sha(z.read('assets/frame-meter.bin')) == host, 'Game host differs from the one installed on Android')
    return apk, signer


def issue(folder):
    check((os.environ.get('GITHUB_REPOSITORY'), os.environ.get('GITHUB_REF'), os.environ.get('RUNNER_ENVIRONMENT')) ==
          (REPO, 'refs/heads/'+BRANCH, 'github-hosted'), 'Unexpected publication context')
    require_public_repository()
    subprocess.run(['git', 'merge-base', '--is-ancestor', SOURCE, os.environ['GITHUB_SHA']], check=True)
    data, signer = player(); app = folder/NAME; app.write_bytes(data)
    verify_android(app, Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0', EDITION, signer)
    if not any(r['ref'] == 'refs/tags/'+TAG for r in api('git/matching-refs/tags/'+TAG)):
        check(api('git/ref/heads/'+BRANCH)['object']['sha'] == os.environ['GITHUB_SHA'], 'Superseded publication request')
        gh('release', 'create', TAG, str(app), '--repo', REPO, '--target', SOURCE, '--prerelease', '--latest=false',
           '--title', '1989 26.22 · Text-only startup snapshot', '--notes-file', str(HERE/'caption-snapshot-notes.md'))
    # An existing tag is verify-only; do not move the tag or replace an APK.
    check_public(TAG, SOURCE, [app], folder, prerelease=True)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d: issue(Path(d))
