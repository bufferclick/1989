"""Lossless text cutouts of actual device captures for the release review (never an APK)."""
from pathlib import Path
import os,sys,json,hashlib,base64,io
from PIL import Image
actor=sys.argv[1]=='actor'
rooms=actor or sys.argv[1]=='rooms'
out=Path(os.environ['RUNNER_TEMP'])/('spawn-observations' if actor else 'studio/out')
for name in ([f'stop-{n}-caption' for n in (1,2,3,4)] if rooms else ['A1-limit-right','A1-limit-left','B1-limit-right','B1-limit-left']):
    p=out/(name+'.png')
    if not p.is_file():continue
    raw=p.read_bytes();im=Image.open(io.BytesIO(raw));box=None
    if not rooms:box=(846,312,1205,365);im=im.convert('L').crop(box).point(lambda v:255 if v>=165 else 0,mode='1')
    buf=io.BytesIO();im.save(buf,'PNG',optimize=True);b=buf.getvalue();assert len(b)<3000
    print('::notice title=Observed '+name+'::'+json.dumps({'source':hashlib.sha256(raw).hexdigest(),'box':box,'png':base64.b64encode(b).decode()}) )
