"""Small review crops from one disposable game run. Full, unprocessed game frames
stay in the artifact. An annotation without a complete JPEG and its digest is not proof.
"""
import base64
import hashlib
import io
import json
import os
import sys
from pathlib import Path
from PIL import Image

CHUNK = 2700

def bounded_jpeg(im):
    im.thumbnail((348, 594))
    while True:
        for quality in (72, 55, 40):
            buf = io.BytesIO(); im.save(buf, 'JPEG', quality=quality, optimize=True)
            data = buf.getvalue()
            if len(data) <= 8 * CHUNK * 3 // 4:
                return data
        # Masonry in all three views can be much more detailed than the dress
        # in the earlier trial. Reduce pixels as well as JPEG quality.
        if min(im.size) <= 128:
            raise ValueError('Image cannot fit the review budget')
        im = im.resize(tuple(round(x*.78) for x in im.size), Image.Resampling.LANCZOS)


def emit(folder, n, choice_only=False):
    assert 1 <= n <= 4
    report = folder/'observed.json'
    if report.is_file() and not choice_only:
        for row in json.loads(report.read_bytes()):
            if row['stop']==n:
                print(f'::notice title=Measured spawn {n}::'+json.dumps(row))
    for shot in (('selected',) if choice_only else ('agent', 'selected', 'last', 'before')):
        f = folder/f'stop-{n}-{shot}.png'
        if f.is_file(): break
    else: return
    with Image.open(f) as im:
        assert im.size == (1440,720)
        box = (1023,36,1410,699) if shot in ('agent','last') else (960,335,1435,605)
        data = bounded_jpeg(im.crop(box).convert('RGB'))
    name = f'{n}-{shot}'; payload = base64.b64encode(data).decode()
    print('::notice title=Spawn image proof::'+json.dumps(dict(name=name, original=f.name, box=box,
          pngSha256=hashlib.sha256(f.read_bytes()).hexdigest(), jpegSha256=hashlib.sha256(data).hexdigest(), bytes=len(data))))
    for i in range(0,len(payload),CHUNK):
        print(f'::notice title=Spawn view {name}::{i} '+payload[i:i+CHUNK])

if __name__=='__main__':
    emit(Path(os.environ['RUNNER_TEMP'])/'spawn-observations',int(sys.argv[1]),'--choice' in sys.argv[2:])
