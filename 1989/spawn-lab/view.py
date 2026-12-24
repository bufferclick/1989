"""Small fixed crops of the disposable Unity test only, in a separate step per stop.
The original full-resolution frames remain in the Actions artifact, not in the mod.
"""
import base64,io,json,os,sys
from pathlib import Path
from PIL import Image

n=int(sys.argv[1]);assert 1<=n<=4
folder=Path(os.environ['RUNNER_TEMP'])/'spawn-observations'
report=folder/'observed.json'
if report.exists():
    for row in json.loads(report.read_text()):
        if row['stop']==n:print('::notice title=Measured spawn '+str(n)+'::'+json.dumps(row))
for shot in ('agent','selected','last','before'):
    f=folder/f'stop-{n}-{shot}.png'
    if f.is_file():break
else:sys.exit(0)
with Image.open(f) as im:
    box=(1023,36,1410,699) if shot in ('agent','last') else (960,335,1435,605)
    im=im.crop(box).convert('RGB');im.thumbnail((348,594))
    for quality in (67,55,44,35):
        buf=io.BytesIO();im.save(buf,'JPEG',quality=quality,optimize=True);s=base64.b64encode(buf.getvalue()).decode()
        if len(s)<=8*2700:break
    else:raise ValueError('Review crop exceeded its annotation budget')
for i in range(0,len(s),2700):print(f'::notice title=Spawn view {n}-{shot}::{i} {s[i:i+2700]}')
