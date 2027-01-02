"""Read the small four-window report from a pinned Android job, without publishing its archive."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

REPO = 'bufferclick/1989'
BRANCH = 'arena/8537d727-captest'


def get(path):
    return json.loads(subprocess.check_output(['gh', 'api', f'repos/{REPO}/{path}']))


def main():
    receipt = json.loads(Path(__file__).with_name('cadence-input.json').read_text())
    run = get(f"actions/runs/{receipt['run']}")
    assert (run['conclusion'],run['head_repository']['full_name'],run['head_branch'],run['head_sha'],run['path']) == (
        'success', REPO, BRANCH, receipt['source'], '.github/workflows/1989-frame-pacing.yml')
    a, = get(f"actions/runs/{run['id']}/artifacts")['artifacts']
    assert (a['name'],a['id'],a['digest'],a['expired']) == ('frame-cadence-not-an-apk', receipt['artifact'],receipt['archiveDigest'],False)
    assert 0 < a['size_in_bytes'] < 64 << 20
    with tempfile.TemporaryDirectory(dir=os.environ['RUNNER_TEMP']) as td:
        p = Path(td)/'cadence.zip'
        with p.open('xb') as out:
            subprocess.run(['gh', 'api', f"repos/{REPO}/actions/artifacts/{a['id']}/zip"], stdout=out, check=True)
        assert p.stat().st_size == a['size_in_bytes'] and 'sha256:'+hashlib.sha256(p.read_bytes()).hexdigest() == a['digest']
        with zipfile.ZipFile(p) as z:
            assert z.namelist().count('frame-cadence.json') == 1 and z.getinfo('frame-cadence.json').file_size < 32*1024
            report=json.loads(z.read('frame-cadence.json'))
    assert set(report) == {'previous', 'paced'}
    for routes in report.values():
        assert set(routes) == {'fresh','restart'}
        for d in routes.values():
            assert 2 <= d['presents'] == d['intervals']+1 and 0 < d['seconds'] < 120
            assert d['medianMs'] > 0 and abs(d['earnedFPS']-d['presents']/d['seconds']) <= .0051
            if 'intervalMs' in d:
                gaps=d['intervalMs'];assert len(gaps)==d['intervals'] and all(t>0 for t in gaps) and max(gaps)==d['longestGapMs']
            if 'visibleRoomBeforeHUD' in d:
                v=d['visibleRoomBeforeHUD'];assert v['sampleHz']==15 and v['distinctViews']>=0 and (v['firstRoom'] is None)==(v['distinctViews']==0)
    print('::notice title=Four matched presentation windows::' + json.dumps(report,separators=(',',':')))

if __name__ == '__main__':
    main()
