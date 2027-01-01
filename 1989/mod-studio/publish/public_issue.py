"""Issue the explicitly requested production APK, with the failed game checks disclosed.

No signing secrets, rebuild, fixture, replacement asset or invented selection receipt.
The normal automatic qualification remains independent and keeps its actual conclusion.
"""
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from release import (BRANCH, HERE, NAME, REPO, api, check, check_player_proof,
                     check_stable_predecessor, check_standalone_player, gh,
                     require_public_repository, sha)
from retention_evidence import retention
from upgrade_pair import edition_code, pair

PACKAGE = 'app.buffer.n1989.player'
BUILDER = '.github/workflows/1989-mod-studio.yml'
QUALIFIER = '.github/workflows/1989-auto-player-release.yml'


def check_source(run, path, source):
    check((run['event'], run['path'], run['head_repository']['full_name'], run['head_branch'], run['head_sha']) ==
          ('push', path, REPO, BRANCH, source), 'Not an edition build on the player branch')


def checked_members(raw):
    # Never unpack an artifact directory into a runner or publish the ZIP. Only
    # these two regular files are inputs; all paths inside them are data.
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members = []
        for name, limit in [(NAME, 16 * 1024**2), ('record.json', 128 * 1024)]:
            hits = [e for e in z.infolist() if e.filename == name]
            check(len(hits) == 1 and 0 < hits[0].file_size <= limit, 'Missing, duplicate or oversized '+name)
            members.append(z.read(hits[0]))
        return members


def verify_android(apk, tools, version, signer):
    # Verify the signed APK, not a certificate file taken out of its ZIP.
    certs = subprocess.check_output([tools/'apksigner', 'verify', '--verbose', '--print-certs', apk], text=True)
    check(re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([0-9a-f]{64})$', certs, re.M) == [signer],
          'APK is not signed by the existing public player signer')
    info = subprocess.check_output([tools/'aapt', 'dump', 'badging', apk], text=True)
    identity = re.search(r"^package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'", info, re.M)
    check(identity and identity.groups() == (PACKAGE, str(edition_code(version)), version), 'Wrong Android package or edition')
    check('application-debuggable' not in info and "application-label:'1989'" in info and
          "launchable-activity: name='app.buffer.n1989.studio.ModStudio'" in info and "sdkVersion:'26'" in info,
          'Not the production Android player')


def download(url, path, size):
    subprocess.run(['curl', '--fail', '--silent', '--show-error', '--location', '--proto', '=https',
                    '--proto-redir', '=https', '--max-filesize', str(size), '--max-time', '120', '--retry', '3',
                    '--output', path, url], check=True)


def check_public(tag, target, files, folder, *, prerelease=False):
    rel = api('releases/tags/'+tag)
    check(rel['tag_name'] == tag and not rel['draft'] and rel['prerelease'] is prerelease and
          api('git/ref/tags/'+tag)['object']['sha'] == target, 'Unexpected public release')
    assets = {a['name']: a for a in rel['assets']}
    check(set(assets) == {p.name for p in files}, 'Unexpected release files')
    for p in files:
        data = p.read_bytes(); a = assets[p.name]
        url = f'https://github.com/{REPO}/releases/download/{tag}/{p.name}'
        check((a['state'], a['browser_download_url'], a['size'], a['digest']) ==
              ('uploaded', url, len(data), 'sha256:'+sha(data)), 'Published metadata differs: '+p.name)
        readback = folder/('public-'+p.name)
        download(url, readback, len(data))  # no Authorization header, no GitHub login
        check(readback.read_bytes() == data, 'Anonymous public bytes differ: '+p.name)
        print(f'::notice title=Verified public file::{url} {len(data)} bytes SHA-256 {sha(data)}', flush=True)


def issue(folder):
    t = json.loads((HERE/'public-issue.json').read_bytes())
    previous, version = pair()
    # This decision applies ONLY to the requested unissued version, never a
    # blanket dismissal of future failed tests or an arbitrary workflow input.
    check((t['previous'], t['edition']) == (previous, version) == ('26.21', '26.22'), 'Wrong publication request')
    src = t['source']; target = os.environ['GITHUB_SHA']; run = t['run']; tag = '1989-player-v'+version
    check(os.environ.get('RUNNER_ENVIRONMENT') == 'github-hosted' and os.environ['GITHUB_REPOSITORY'] == REPO and
          os.environ['GITHUB_REF'] == 'refs/heads/'+BRANCH, 'Unexpected publisher context')
    check(all(re.fullmatch('[0-9a-f]{40}', x) for x in [src, target]) and
          all(re.fullmatch('[0-9a-f]{64}', t[k]) for k in ['apkSha256','archiveSha256']), 'Invalid pinned identities')
    require_public_repository()
    subprocess.run(['git','merge-base','--is-ancestor',src,target],check=True)
    build = api(f'actions/runs/{run}'); check_source(build, BUILDER, src)
    qualification = api(f"actions/runs/{t['qualificationRun']}"); check_source(qualification, QUALIFIER, src)
    check(build['status'] == qualification['status'] == 'completed' and qualification['conclusion'] == 'failure',
          'Expected the stopped qualification named in the release notes')
    job = api(f"actions/jobs/{t['buildJob']}")
    check((job['run_id'],job['head_sha'],job['name'],job['run_attempt']) == (run,src,'build',build['run_attempt']), 'Different build execution')
    steps = {s['name']:s['conclusion'] for s in job['steps']}
    for name in ('Sign the permanent player with its retained release identity (no fallback)',
                 'Retain a populated public save across both in-place updates',
                 'Build, sign and export from the actual manager; install and compare both games'):
        check(steps.get(name) == 'success', 'Required production player step did not pass: '+name)
    check(steps.get('Update the public populated Stats game and play from the installer') == 'failure',
          'Stated Stats result differs from this job')
    a = api(f"actions/artifacts/{t['artifact']}")
    check((a['name'],a['workflow_run']['id'],a['workflow_run']['head_sha'],a['digest']) ==
          ('mod-studio-output',run,src,'sha256:'+t['archiveSha256']) and not a['expired'] and
          0 < a['size_in_bytes'] <= 128*1024**2 and job['started_at'] <= a['created_at'] <= job['completed_at'],
          'Not the pinned build output')
    archive = folder/'build.zip'
    with archive.open('wb') as f:
        subprocess.run(['gh','api',f"repos/{REPO}/actions/artifacts/{a['id']}/zip"], stdout=f, check=True)
    raw = archive.read_bytes()
    check(len(raw) == a['size_in_bytes'] and sha(raw) == t['archiveSha256'], 'Build archive digest mismatch')
    apk, proof = checked_members(raw); record = json.loads(proof); m = record['manager']
    prev_bytes = (HERE.parents[1]/'checks/results/mod-studio'/('v'+previous)/'record.json').read_bytes()
    prior = json.loads(prev_bytes)['manager']; signer, = prior['signerSha256']
    prior_assets = {a['name']: a for a in api('releases/tags/1989-player-v'+previous)['assets']}
    check(prior_assets['tested-player.json']['digest'] == 'sha256:'+sha(prev_bytes) and
          prior_assets[NAME]['digest'] == 'sha256:'+prior['sha256'] and
          (prior['package'],prior['versionName'],prior['versionCode']) == (PACKAGE,previous,edition_code(previous)),
          'Predecessor is not the issued player')
    check((record['source'], record['run'], m['package'], m['versionName'],m['versionCode'],m['bytes'],m['sha256'],m['signerSha256']) ==
          (src,run,PACKAGE,version,edition_code(version),len(apk),sha(apk),[signer]) and sha(apk) == t['apkSha256'],
          'Selected APK does not match the installed player record')
    check_player_proof(record); check_standalone_player(apk, requires_visual=True)
    saves, = [v for v in api(f'actions/runs/{run}/artifacts')['artifacts'] if v['name']=='populated-save-retention']
    retention(api,job['id'],saves,src,run,prior,m)
    app = folder/NAME; app.write_bytes(apk)
    verify_android(app, Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0', version, signer)
    publish_verified(folder, app, proof, signer, version, previous, src, target)


def publish_verified(folder, app, proof, signer, version, previous, src, target):
    apk = app.read_bytes(); tag = '1989-player-v'+version
    feed = dict(schema=1, channel='stable', package=PACKAGE, version=version, versionCode=edition_code(version),
                bytes=len(apk), apk='downloads/'+NAME, sha256=sha(apk), signerSha256=signer)
    manifest = folder/'latest.json'; manifest.write_text(json.dumps(feed, indent=2)+'\n')
    device = folder/'tested-player.json'; device.write_bytes(proof)  # actual installed-player record, not an all-green claim
    files = [app, manifest, device]
    if any(r['ref']=='refs/tags/'+tag for r in api('git/matching-refs/tags/'+tag)):
        check_public(tag,target,files,folder); return  # verify only; never overwrite
    check_stable_predecessor(version, signer, folder, previous)
    check(api('git/ref/heads/'+BRANCH)['object']['sha'] == target, 'Publication request was superseded')
    notes = folder/'notes.md'
    notes.write_text((HERE/f'public-{version}-notes.md').read_text()+f'\nAPK SHA-256: `{sha(apk)}` · [source](https://github.com/{REPO}/commit/{src})\n')
    gh('release','create',tag,*map(str,files),'--repo',REPO,'--target',target,'--latest=false',
       '--title',f'1989 {version} for Android','--notes-file',str(notes))
    check_public(tag,target,files,folder)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d: issue(Path(d))
