"""Bounded review images from disposable Android tests, never app data or packages.
Only resize/compress the named captured frame (no recolouring, masks or syntheses).
Ranking normal camera frames by costume colour only helps find candidates for a
human to look at. It does not establish the presence or likeness of an actor.
"""
import base64,hashlib,io,json,sys
from pathlib import Path
from PIL import Image


def ordinary(folder,label):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skin-studio'))
    from ordinary_view import costume_score
    picks=sorted(folder.glob('play-'+label+'-??.jpg'));assert len(picks) in (15,45) and all(f.name==f'play-{label}-{i:02d}.jpg' for i,f in enumerate(picks))
    def area(f):
        with Image.open(f) as im:
            assert im.size==(1440,720);return costume_score(im,label)
    # Do not silently discard misses: print all input frame names and scores.
    scored={f:area(f) for f in picks};print('::notice title=Ordinary camera samples::'+json.dumps({f.name:n for f,n in scored.items()}));return max(scored,key=scored.get)


def emit(f,tag):
    with Image.open(f) as im:
        assert im.size==(1440,720);view=im.convert('RGB')
    if tag=='actor-dio':
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skin-studio'))
        from viewports import pixel_box
        view=view.crop(pixel_box('overview',*view.size))
    for width in (min(view.width,688),min(view.width,576),min(view.width,480),min(view.width,384),288):
        b=io.BytesIO();view.resize((width,round(width*view.height/view.width)),Image.Resampling.LANCZOS).save(b,'JPEG',quality=73,optimize=True);data=b.getvalue();payload=base64.b64encode(data).decode('ascii')
        if len(payload)<=8*2950:break
    assert len(payload)<=8*2950
    print('::notice title=Review '+tag+' file::'+json.dumps(dict(frame=f.name,jpeg=hashlib.sha256(data).hexdigest(),source=hashlib.sha256(f.read_bytes()).hexdigest())))
    for i in range(0,len(payload),2950):print('::notice title=Review '+tag+' pixels::'+str(i)+' '+payload[i:i+2950])

if __name__=='__main__':
    folder=Path(sys.argv[1]);tag=sys.argv[2];assert tag in ('dio','hierophant','options','controls','actor-dio','library','uncovered')
    if tag in ('dio','hierophant'):f=ordinary(folder,tag)
    elif tag in ('library','uncovered'):f=folder/('browser-before-close.png' if tag=='library' else 'browser-uncovered.png')
    elif tag=='actor-dio':f=folder/'dio-overview-actor.png'
    elif tag=='options':f=folder/'paired-1-options-again.png'
    else:f=folder/'touch-stick-leftHeld.png'
    emit(f,tag)
