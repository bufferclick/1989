"""Review named game screenshots from one pinned failed job, without unpacking its archive."""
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


def verified_archive(row):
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
    return data


def png(z, name):
    files = [e for e in z.infolist() if e.filename == name]
    if len(files) != 1 or not 0 < files[0].file_size < 4 << 20:
        raise ValueError('Missing, ambiguous or oversized game capture: ' + name)
    return z.read(files[0])


def overview(z, body):
    """Recount the entire original inset, *before* downsampling for display.

    The filenames and camera coordinates are fixed for the single-camera trial;
    a receipt cannot direct us to read arbitrary contents. No images are inferred
    from the models. Area includes accessory geometry, even with the blank mesh.
    """
    import base64
    from PIL import Image, ImageChops
    box = (968,53,1394,407)
    def frame(name):
        data = png(z, name)
        with Image.open(io.BytesIO(data)) as im:
            if im.format != 'PNG' or im.size != (1440,720):
                raise ValueError('Expected a full landscape game PNG')
            crop = im.convert('RGB').crop(box)
        mask = Image.new('L', (160,144))
        mask.putdata([0 if g > 140 and g > max(r,b)+70 else 255 for r,g,b in crop.resize(mask.size).getdata()])
        return crop, mask, hashlib.sha256(data).hexdigest()

    result = {}
    for choice in ('narrow','wide','empty'):
        first = choice + ('-motion.png' if choice == 'empty' else '-actor.png')
        crop, mask, digest = frame(first)
        count = mask.histogram()[255]; row = dict(member=first, pngSHA256=digest, box=box, foreground=count)
        if choice == 'empty':
            low, high = body['emptyForegroundRange']
            if not 65 < low <= count <= high:
                raise ValueError('Last blank frame does not reproduce the failed negative')
        else:
            if count != body[choice]['foregroundAreas'][0]:
                raise ValueError('First frame and reported area disagree: '+choice)
            _, last, last_hash = frame(choice+'-motion.png')
            row.update(lastPngSHA256=last_hash, firstToLastChanged=ImageChops.difference(mask,last).histogram()[255])
        crop.thumbnail((192,160)); f = io.BytesIO(); crop.save(f,'JPEG',quality=65)
        row['jpeg'] = base64.b64encode(f.getvalue()).decode(); assert len(row['jpeg']) < 5200
        result[choice] = row
    return result


def main():
    from PIL import Image
    root = ROOT/'checks/results/working-player'
    row = json.loads((root/'frame-request.json').read_bytes())
    kind = row.get('inspection','last-frame')
    with zipfile.ZipFile(io.BytesIO(verified_archive(row))) as z:
        if kind == 'whole-body':
            proof = json.loads((root/'controls-and-startup/skin-swaps-and-blank.json').read_bytes())
            assert row['profile'] == 'skin' and proof['conclusion'] == 'failure'
            assert all(proof[k] == row[k] for k in ('run','job','source')) and (proof['artifact']['id'], proof['artifact']['digest']) == (row['archive'], row['digest'])
            for choice, item in overview(z, proof['wholeBody']).items():
                # Checks truncates one annotation at 4096 characters. Send at
                # most three notices per case (metadata + up to two pieces).
                import base64
                payload = item.pop('jpeg')
                item['thumbnailSHA256'] = hashlib.sha256(base64.b64decode(payload,validate=True)).hexdigest()
                item['encodedLength'] = len(payload)
                print('::notice title=Reviewed whole-body '+choice+'::'+json.dumps(item,separators=(',',':')),flush=True)
                for offset in range(0,len(payload),2700):
                    print(f'::notice title=Whole-body crop {choice}::{offset} '+payload[offset:offset+2700],flush=True)
            return
        if kind != 'last-frame':raise ValueError('Unknown inspection')
        data = png(z,'last-frame.png')
    with Image.open(io.BytesIO(data)) as im:
        assert im.format == 'PNG' and im.size in ((1440,720),(720,1440)); im.verify()
    f = Path(os.environ['RUNNER_TEMP'])/'reviewed-last-frame.png'; f.write_bytes(data)
    sys.path.insert(0, str(ROOT/'mod-studio/publish'))
    from read_game_frame import summary
    summary(f, ROOT/'checks/results/mobile-1.3.3/play-menu/before-play.png')


if __name__ == '__main__':main()
