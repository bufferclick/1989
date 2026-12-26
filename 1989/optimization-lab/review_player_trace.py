"""Recompute the selected *stable player's* measurements during its read-only handoff."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from read_archive import read_archive
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'1989/mod-studio/publish'))
from release import REPO, BRANCH, api, build_outputs, check_budget_proof
from run_evidence import outputs
from upgrade_pair import pair, edition_code


def main():
    _, version = pair()
    if edition_code(version) < 26017:  # No GO slot or corresponding trace on those editions.
        return
    results = ROOT/'1989/checks/results/mod-studio'/('v'+version)
    load = lambda name: json.loads((results/name).read_bytes())
    benchmark = load('benchmark.json'); record = load('record.json'); origin = load('provenance.json')
    run, source = record['run'], record['source']
    check_budget_proof(benchmark, record['manager'], source, run)
    route = f'actions/runs/{run}'; r = api(route)
    if (r['conclusion'], r['head_sha'], r['head_branch'], r['head_repository']['full_name'], r['path']) != (
            'success', source, BRANCH, REPO, '.github/workflows/1989-mod-studio.yml'):
        raise ValueError('Wrong device workflow')
    jobs, artifacts = outputs(api, route, r, *build_outputs(version))
    a = artifacts['render-budget-benchmark']
    if a['expired'] or not 0 < a['size_in_bytes'] <= 128 << 20 or origin['jobs']['rooms / budget'] != jobs['rooms / budget']['id']:
        raise ValueError('Missing benchmark from selected execution')
    item = {k: a[k] for k in ('id', 'name', 'digest', 'size_in_bytes')}
    receipt = dict(test=benchmark, source=source, run=run, artifact=item)
    with tempfile.TemporaryDirectory() as d:
        archive = Path(d)/'measured.zip'
        with archive.open('xb') as f:
            subprocess.run(['gh','api',f"repos/{REPO}/actions/artifacts/{a['id']}/zip"], stdout=f, check=True)
        text, traces = read_archive(receipt, archive)
    print(text)
    print('::notice title=Selected frame archive::' + json.dumps(item))
    for take, stamps in traces.items():
        series = json.dumps(stamps, separators=(',', ':'))
        if len(series) < 60000:  # The full data always remains in the verified Actions artifact.
            print(f'::notice title=Selected timestamps {take}::' + series)


if __name__ == '__main__': main()
