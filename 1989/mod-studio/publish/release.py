"""Publish exactly one reviewed APK. Run only from the phone release job.

Do not rebuild/re-sign, publish the artifact ZIP, replace an asset or spend a daily-manager tag.
The explicit receipt is updated only after the Android device job and screen review have passed.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

REPO = 'bufferclick/1989'
BRANCH = 'arena/8537d727-captest'
TAG = '1989-android-v3'
NAME = '1989.apk'
URL = f'https://github.com/{REPO}/releases/download/{TAG}/{NAME}'
HERE = Path(__file__).resolve().parent


def gh(*args):
    return subprocess.check_output(['gh', *args], text=True).strip()


def api(path):
    return json.loads(gh('api', f'repos/{REPO}/{path}'))


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    check((os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_REF'], os.environ['RUNNER_ENVIRONMENT']) ==
          (REPO, 'refs/heads/' + BRANCH, 'github-hosted'), 'Unexpected release context')
    receipt = json.loads((HERE / 'edition.json').read_text())
    run, src, artifact, digest = (receipt[k] for k in ('run', 'source', 'artifact', 'apkSha256'))
    check(receipt['tag'] == TAG and type(run) is int and type(artifact) is int and
          re.fullmatch('[0-9a-f]{40}', src) and re.fullmatch('[0-9a-f]{64}', digest), 'Invalid release receipt')
    subprocess.run(['git', 'merge-base', '--is-ancestor', src, os.environ['GITHUB_SHA']], check=True)
    route = f'actions/runs/{run}'
    r = api(route)
    check((r['conclusion'], r['head_sha'], r['head_branch'], r['head_repository']['full_name'], r['path']) ==
          ('success', src, BRANCH, REPO, '.github/workflows/1989-mod-studio.yml'), 'Wrong Android build')
    jobs = api(route + '/jobs')['jobs']
    check(len(jobs) == 2 and {j['name'] for j in jobs} == {'build', 'review'} and
          all(j['conclusion'] == 'success' for j in jobs), 'Android checks did not pass')
    art, = api(route + '/artifacts')['artifacts']
    check(art['id'] == artifact and art['name'] == 'mod-studio-output' and not art['expired'] and
          art['size_in_bytes'] <= 64 * 1024**2, 'Not the reviewed artifact')
    with tempfile.TemporaryDirectory(dir=os.environ['RUNNER_TEMP']) as temp:
        d = Path(temp)
        archive = d / 'checked.zip'
        with archive.open('xb') as out:
            subprocess.run(['gh', 'api', f'repos/{REPO}/actions/artifacts/{artifact}/zip'], stdout=out, check=True)
        check('sha256:' + sha(archive.read_bytes()) == art['digest'], 'Artifact digest mismatch')
        with zipfile.ZipFile(archive) as z:
            check(len(z.namelist()) == len(set(z.namelist())) and 0 < z.getinfo(NAME).file_size < 16 * 1024**2
                  and z.getinfo('record.json').file_size < 512 * 1024, 'Invalid members')
            data = z.read(NAME)
            record = json.loads(z.read('record.json'))
        manager = record['manager']
        check((record['source'], record['run'], record['api'], record['foreignCopyKept'], record['stockStillExact']) ==
              (src, run, 34, True, True) and len(record['builds']) == 5, 'Player/device record mismatch')
        check((manager['package'], manager['label'], manager['bytes'], manager['sha256'], record['sha256'][NAME], sha(data)) ==
              ('app.buffer.n1989.signed', '1989', len(data), digest, digest, digest), 'Not the tested player APK')
        file = d / NAME
        file.write_bytes(data)
        notes = d / 'notes.md'
        notes.write_text(f'''[**Download 1989.apk**]({URL}) · Android 9 or later. No ZIP, PC or account needed.

1. Install and open **1989**. Use your installed Granny: Legacy Mobile 1.3.3, or choose the original APK when asked. The game is not included.
2. Tap **Add mod** and pick an included mod or a `.roto` file. The signing button counts mods that actually contribute a setting.
3. Tap **Sign Granny** with the count shown, then **Save signed APK**. Open the saved file in Android Files to install your separate game copy.

**Keep any earlier 1989 installation and its data.** This preview installs alongside it; it does not take over its key or saves. If another signer owns an existing game copy, choose **Make separate copy** for new saves, or cancel and keep using the earlier app. Do not uninstall a manager to force an update. In-place updates to the preview itself are not guaranteed.

[Android 14 sign, save and install test](https://github.com/{REPO}/actions/runs/{run}) · [Actual phone screen](https://github.com/{REPO}/blob/{os.environ['GITHUB_SHA']}/1989/checks/results/mod-studio/v3/loaded.png)

`{NAME}` · {len(data):,} bytes · SHA-256 `{digest}`
''')
        # New-release-only: `gh release create` refuses an existing release. Never clobber or retag.
        refs = api('git/matching-refs/tags/' + TAG)
        check(not any(ref['ref'] == 'refs/tags/' + TAG for ref in refs), 'Release tag already exists; not modifying it')
        gh('release', 'create', TAG, str(file), '--repo', REPO, '--target', src, '--prerelease', '--latest=false',
           '--title', '1989 for Android · Add mods and sign Granny', '--notes-file', str(notes))
        hosted = api('releases/tags/' + TAG)
        asset, = hosted['assets']
        check(not hosted['draft'] and hosted['prerelease'] and api('git/ref/tags/' + TAG)['object']['sha'] == src and
              (asset['state'], asset['name'], asset['size'], asset['browser_download_url']) == ('uploaded', NAME, len(data), URL),
              'Unexpected published release')
        public = d / 'from-release.apk'
        subprocess.run(['curl', '--fail', '--silent', '--show-error', '--location', '--proto', '=https', '--proto-redir', '=https',
                        '--retry', '3', '--output', public, URL], check=True)
        check(sha(public.read_bytes()) == digest, 'Public download did not match the device-tested bytes')
        print(f'::notice title=Verified public APK::{URL} {len(data)} {digest}', flush=True)


if __name__ == '__main__':
    main()
