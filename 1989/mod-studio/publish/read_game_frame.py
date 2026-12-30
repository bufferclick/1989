"""Read only a failed title capture from the disposable game-upgrade AVD.
No game archive, app sandbox, auth, release asset, or game code is needed.
"""
import base64,hashlib,io,json,sys
from pathlib import Path
from PIL import Image,ImageChops,ImageStat

def summary(file,reference):
    with Image.open(file) as f: im=f.convert('RGB')
    if im.size not in ((1440,720),(720,1440)):raise ValueError('Unexpected AVD capture size')
    info={'screen':im.size,'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'averageRGB':[round(v,1) for v in ImageStat.Stat(im).mean]}
    if im.size==(1440,720):
        with Image.open(reference) as r:
            info['titleBoxLumaErrors']=[round(ImageStat.Stat(ImageChops.difference(im.crop(box).convert('L'),r.crop(box).convert('L'))).mean[0],1) for box in ((878,51,1248,225),(1103,238,1248,296),(258,348,426,432),(268,552,389,604))]
    print('::notice title=Unmatched game surface::'+json.dumps(info),flush=True)
    im.thumbnail((640,320));buf=io.BytesIO();im.save(buf,'JPEG',quality=50);b=buf.getvalue()
    if len(b)>16500:im.thumbnail((460,230));buf=io.BytesIO();im.save(buf,'JPEG',quality=50);b=buf.getvalue()
    payload=base64.b64encode(b).decode();assert len(payload)<=8*2700
    for i in range(0,len(payload),2700):print('::notice title=Upgrade capture::'+str(i)+' '+payload[i:i+2700],flush=True)


def stopped_title(r, label):
    """Best-effort diagnostic, never a replacement for the failed title assertion."""
    try:
        raw=r.base.snap(r.COPY)
        if raw is None:return  # no current game frame; don't reuse another launch's PNG
        path=r.OUT/(label+'-unmatched-title.png');path.write_bytes(raw)
        summary(path,r.base.REFS/'before-play.png')
    except Exception as err:
        print('::notice title=Title diagnostic unavailable::'+type(err).__name__,flush=True)

if __name__=='__main__':summary(Path(sys.argv[1]),Path(__file__).resolve().parents[2]/'checks/results/mobile-1.3.3/play-menu/before-play.png')
