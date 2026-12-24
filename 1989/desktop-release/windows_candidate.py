"""Read back a portable editor built and exercised by the pinned Windows workflow.
Never build, execute, sign or publish the downloaded program here.
"""
import hashlib
import io
import json
import re
import shutil
import struct
import subprocess
import zipfile
from pathlib import Path

REPO = 'bufferclick/1989'
BRANCH = 'arena/8537d727-captest'
WORKFLOW = '.github/workflows/1989-roto-projects.yml'
EXE = 'roto-mod-compiler.exe'
MIB = 1024 * 1024


def get(route):
    return json.loads(subprocess.check_output(['gh', 'api', f'repos/{REPO}/{route}']))


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def inspect_smoke(pack):
    with zipfile.ZipFile(io.BytesIO(pack)) as z:
        slot = 'overlay/world/gravity.json'
        assert sorted(z.namelist()) == ['manifest.json', slot]
        assert all(0 < entry.file_size <= 4096 for entry in z.infolist())
        manifest = json.loads(z.read('manifest.json')); body = z.read(slot)
        assert (manifest['title'], manifest['creator'], manifest['target']) == ('Moon room', 'Test author', 'granny-legacy-android')
        assert re.fullmatch(rb'1989\.bundle/1:[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}', z.comment)
        assert manifest['files'] == [dict(path=slot, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())]
        assert json.loads(body) == {'multiplier': 0.5}


def stage_windows(edition, folder):
    sha = edition['source']; run = edition['run']; artifact = edition['artifact']
    assert type(run) is int and type(artifact) is int and re.fullmatch('[a-f0-9]{40}', sha)
    route = f'actions/runs/{run}'; r = get(route)
    assert (r['id'], r['head_sha'], r['conclusion'], r['path'], r['head_branch'], r['head_repository']['full_name']) == (run, sha, 'success', WORKFLOW, BRANCH, REPO)
    subprocess.run(['git', 'merge-base', '--is-ancestor', sha, 'HEAD'], check=True)
    subprocess.run(['git', 'diff', '--exit-code', sha, 'HEAD', '--', '1989roto/desktop', '1989roto/tools', 'pc-builder/requirements-win.lock', WORKFLOW], check=True)
    job, = get(route+'/jobs')['jobs']; assert (job['name'], job['conclusion']) == ('windows','success')
    a, = get(route+'/artifacts')['artifacts']
    assert (a['id'], a['name'], a['expired'], a['digest']) == (artifact, 'electron-roto-windows-x64', False, edition['archiveDigest']) and 0 < a['size_in_bytes'] <= 220*MIB
    folder.mkdir(); archive = folder/'tested.zip'; exe = folder/EXE
    with archive.open('xb') as out:
        subprocess.run(['gh','api',f'repos/{REPO}/actions/artifacts/{artifact}/zip'], stdout=out, check=True)
    assert archive.stat().st_size == a['size_in_bytes'] and 'sha256:'+digest(archive) == a['digest']
    with zipfile.ZipFile(archive) as z:
        assert sorted(z.namelist()) == ['From-EXE.roto', 'compiler.png', EXE]
        assert 32*MIB < z.getinfo(EXE).file_size <= 220*MIB and 0 < z.getinfo('From-EXE.roto').file_size <= 16384 and 24 < z.getinfo('compiler.png').file_size <= 8*MIB
        png = z.read('compiler.png'); assert png[:16] == b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR'
        dimensions = struct.unpack_from('>II',png,16); assert all(200 <= n <= 8192 for n in dimensions)
        pack = z.read('From-EXE.roto'); inspect_smoke(pack)
        with z.open(EXE) as src, exe.open('xb') as dst:
            shutil.copyfileobj(src, dst, MIB)
    with exe.open('rb') as f:
        h = f.read(64); assert h[:2] == b'MZ'; offset, = struct.unpack_from('<I', h, 60)
        assert 64 <= offset < MIB; f.seek(offset); assert f.read(4) == b'PE\0\0'
    return dict(windowsRun=run, job=job['id'], source=sha, artifact=artifact, archiveDigest=a['digest'],
                exeBytes=exe.stat().st_size, exeSha256=digest(exe), smokePackSha256=hashlib.sha256(pack).hexdigest(),
                formPngSha256=hashlib.sha256(png).hexdigest(), formSize=list(dimensions))


if __name__ == '__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('receipt', type=Path);p.add_argument('folder',type=Path);args=p.parse_args()
    print('::notice title=Checked Windows candidate::'+json.dumps(stage_windows(json.loads(args.receipt.read_bytes()), args.folder)), flush=True)
