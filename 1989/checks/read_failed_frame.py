"""View one bounded public-game screenshot, not the contents of an arbitrary artifact."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {
    'skin': ('1989-skin-device', 'skin', 'installed-skin-observations'),
    'budget': ('1989-mod-studio', 'rooms / budget', 'render-budget-benchmark'),
}
REPO = 'bufferclick/1989'
BRANCH = 'arena/8537d727-captest'


def get(route):
    return subprocess.check_output(['gh', 'api', f'repos/{REPO}/{route}'], timeout=60)


def screen(row):
    workflow, name, archive = PROFILES[row['profile']]
    assert type(row['run']) is int and type(row['job']) is int and type(row['archive']) is int
    assert re.fullmatch('[a-f0-9]{40}', row['source']) and re.fullmatch('sha256:[a-f0-9]{64}', row['digest'])
    route = f"actions/runs/{row['run']}"
    run = json.loads(get(route)); attempt = run['run_attempt']
    assert (run['head_repository']['full_name'], run['head_branch'], run['head_sha'], run['path'], run['event'], run['conclusion']) == (
        REPO, BRANCH, row['source'], f'.github/workflows/{workflow}.yml', 'push', 'failure')
    job, = [j for j in json.loads(get(f'{route}/attempts/{attempt}/jobs'))['jobs'] if j['id'] == row['job']]
    assert job['head_sha'] == row['source'] and job['name'] == name and job['conclusion'] == 'failure'
    a, = [a for a in json.loads(get(route+'/artifacts'))['artifacts'] if a['id'] == row['archive']]
    assert (a['name'], a['digest']) == (archive, row['digest']) and not a['expired']
    assert job['started_at'] <= a['created_at'] <= job['completed_at'] and 0 < a['size_in_bytes'] < 32 << 20
    data = get(f"actions/artifacts/{a['id']}/zip")
    assert len(data) == a['size_in_bytes'] and 'sha256:'+hashlib.sha256(data).hexdigest() == row['digest']
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.namelist().count('last-frame.png') == 1 and 0 < z.getinfo('last-frame.png').file_size < 4 << 20
        return z.read('last-frame.png')


if __name__ == '__main__':
    from PIL import Image
    row = json.loads((ROOT/'checks/results/working-player/frame-request.json').read_bytes())
    data = screen(row)
    with Image.open(io.BytesIO(data)) as im:
        assert im.format == 'PNG' and im.size in ((1440,720),(720,1440)); im.verify()
    f = Path(os.environ['RUNNER_TEMP'])/'reviewed-last-frame.png'; f.write_bytes(data)
    sys.path.insert(0, str(ROOT/'mod-studio/publish'))
    from read_game_frame import summary
    summary(f, ROOT/'checks/results/mobile-1.3.3/play-menu/before-play.png')
