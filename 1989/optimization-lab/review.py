"""Lossless text cutouts of actual device captures for the release review (never an APK)."""
from pathlib import Path
import os,sys,json,hashlib,base64,io
from PIL import Image
actor=sys.argv[1]=='actor'
rooms=actor or sys.argv[1]=='rooms'
out=Path(os.environ['RUNNER_TEMP'])/('spawn-observations' if actor else 'studio/out')
if sys.argv[1]=='rooms' and (out/'standalone-mod.json').exists():
    record=json.loads((out/'standalone-mod.json').read_bytes())
    if record.get('selector')=='GSS':
        observed={k:hashlib.sha256((out/(k+'.png')).read_bytes()).hexdigest() for k in ['cold-saved-rooms',*(f'stop-{n}-selected' for n in range(1,5))]}
        assert observed==record['roomScreens'] and len(set(observed.values()))>=4
        print('::notice title=Observed GSS room pages::'+json.dumps(observed));sys.exit(0)
for name in ([f'stop-{n}-caption' for n in (1,2,3,4)] if rooms else [name+'-limit-active' for name in ('A1','B1','B2','A2')]):
    p=out/(name+'.png')
    if not p.is_file():continue
    raw=p.read_bytes();im=Image.open(io.BytesIO(raw));box=None
    if not rooms:box=(846,312,1205,365);im=im.convert('L').crop(box).point(lambda v:255 if v>=165 else 0,mode='1')
    buf=io.BytesIO();im.save(buf,'PNG',optimize=True);b=buf.getvalue();assert len(b)<3000
    print('::notice title=Observed '+name+'::'+json.dumps({'source':hashlib.sha256(raw).hexdigest(),'box':box,'png':base64.b64encode(b).decode()}) )

if sys.argv[1]=='rooms':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'spawn-lab'))
    from review_caption import match
    scores=[]
    for n in range(1,5):
        with Image.open(out/f'stop-{n}-caption.png') as im:scores.append(match(im,n))
    print('::notice title=Four reviewed caption matches::'+json.dumps(scores),flush=True)

elif sys.argv[1] in ('budget','limit'):
    # Keep this required receipt out of the emulator step's annotation quota.
    # Read the actual completed report and independently recompute its timings.
    from report import compare
    take=('A1','B1','B2','A2');record=json.loads((out/'benchmark.json').read_bytes())
    assert record['run']==int(os.environ['GITHUB_RUN_ID']) and record['source']==os.environ['GITHUB_SHA']
    print(compare(record,{k:json.loads((out/(k+'-timestamps.json')).read_bytes()) for k in take}),flush=True)
    print('::notice title=GrannyOptimized benchmark::'+json.dumps(record,separators=(',',':')),flush=True)
