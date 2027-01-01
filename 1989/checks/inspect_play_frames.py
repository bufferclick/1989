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


def walk(folder):
    # Read *every* phase, even when the first measured centre fails the trial.
    # No new input, tolerance changes, or modification of the retained PNGs.
    root=Path(__file__).resolve().parents[1]
    sys.path[:0]=[str(root/'stock-lab'),str(root/'control-studio')]
    from layout_vision import white_disk
    from held_gesture import posture_mask,crouched,room_scale,horizontal_look
    names=['rest','still','advancing','preCrouch','postCrouch','stillWalking',*['walkingLook'+str(i) for i in range(1,7)],'walkEnded']
    frames={}
    for name in names:
        with Image.open(folder/f'touch-simultaneous-{name}.png') as im:
            assert im.size==(1440,720);frames[name]=im.convert('RGB')
    standing=posture_mask(frames['rest']);values={}
    for name,im in frames.items():
        mask=posture_mask(im);values[name]=dict(stick=white_disk(im,full_screen=True)['center'],postureArea=mask.histogram()[-1],crouched=crouched(mask,standing))
    print('::notice title=Observed three-contact frames::'+json.dumps(values),flush=True)
    for title,read in [('World after posture release',lambda:dict(postToHeld=room_scale(frames['postCrouch'],frames['stillWalking']),idle=room_scale(frames['rest'],frames['still']))),
                       ('Look during held movement',lambda:horizontal_look([frames[n] for n in names[5:-1]]))]:
        try:result=read()
        except ValueError as err:result={'notMeasured':str(err)}
        print('::notice title='+title+'::'+json.dumps(result),flush=True)
    return folder/'touch-simultaneous-stillWalking.png'


def cold_last(folder):
    # The failed launch was recorded from BEFORE the activity start. Read the
    # last *encoded* frame, not a later relaunch, generated frame or memory dump.
    import subprocess
    from imageio_ffmpeg import get_ffmpeg_exe
    video=folder/'boot-without-stats.mp4';assert 0<video.stat().st_size<=48<<20
    target=folder/'stopped-plain-last.png'
    subprocess.run([get_ffmpeg_exe(),'-nostdin','-y','-loglevel','error','-i',str(video),'-map','0:v:0','-an','-fps_mode','passthrough','-update','1',str(target)],check=True,timeout=80)
    return target


def emit(f,tag):
    with Image.open(f) as im:
        assert im.size==((720,360) if tag=='stopped-plain' else (1440,720));view=im.convert('RGB')
    if tag=='actor-dio':
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skin-studio'))
        from viewports import pixel_box
        view=view.crop(pixel_box('overview',*view.size))
    if tag in ('grandpa-2','grandpa-4'):
        # All three existing eye-level camera viewports occupy this strip. Do
        # not recolour, rearrange or label them with a guessed room name.
        view=view.crop((round(.71*view.width),round(.05*view.height),round(.98*view.width),round(.97*view.height)))
    for width in dict.fromkeys(min(view.width,w) for w in (688,576,480,384,288,224,160)):
        b=io.BytesIO();view.resize((width,round(width*view.height/view.width)),Image.Resampling.LANCZOS).save(b,'JPEG',quality=73,optimize=True);data=b.getvalue();payload=base64.b64encode(data).decode('ascii')
        if len(payload)<=8*2950:break
    assert len(payload)<=8*2950
    print('::notice title=Review '+tag+' file::'+json.dumps(dict(frame=f.name,jpeg=hashlib.sha256(data).hexdigest(),source=hashlib.sha256(f.read_bytes()).hexdigest())))
    for i in range(0,len(payload),2950):print('::notice title=Review '+tag+' pixels::'+str(i)+' '+payload[i:i+2950])

if __name__=='__main__':
    folder=Path(sys.argv[1]);tag=sys.argv[2];assert tag in ('dio','hierophant','options','controls','actor-dio','library','uncovered','walk','grandpa-2','grandpa-4','hunt-cue','fast-art','stopped-plain')
    if tag=='walk':f=walk(folder)
    elif tag in ('dio','hierophant'):f=ordinary(folder,tag)
    elif tag in ('library','uncovered'):f=folder/('browser-before-close.png' if tag=='library' else 'browser-uncovered.png')
    elif tag in ('grandpa-2','grandpa-4'):
        trial={'grandpa-2':4,'grandpa-4':2}[tag];f=folder/f'paired-{trial}-Grandpa.png'
        report=json.loads((folder/'paired-spawns.json').read_bytes())['trials'][trial-1]
        assert report['measured']['Grandpa']['index']==int(tag[-1])-1 and report['grandpaSliderOn'] is True
        print('::notice title=Measured marker::'+json.dumps(report['measured']['Grandpa']))
    elif tag=='fast-art':
        tile=folder/'fast-intro-game-icon.png';assert Image.open(tile).size==(48,48) and tile.stat().st_size<8192
        print('::notice title=Measured Fast Intro tile::'+base64.b64encode(tile.read_bytes()).decode('ascii'),flush=True)
        f=folder/'fast-intro-game-row.png'
    elif tag=='stopped-plain':f=cold_last(folder)
    elif tag=='hunt-cue':
        trial=json.loads((folder/'hunt-output.json').read_bytes())['trials']['customOpponent'];blocks=trial['blocks']
        i=next(i for i,b in enumerate(blocks) if b['chase']>=5)
        print('::notice title=First retained hunt cue::'+json.dumps(dict(block=i+1,observation=blocks[i],options=trial['options'])),flush=True)
        f=folder/'hunt-customOpponent-cue.png'
    elif tag=='actor-dio':f=folder/'dio-overview-actor.png'
    elif tag=='options':f=folder/'paired-1-options-again.png'
    else:f=folder/'touch-stick-leftHeld.png'
    emit(f,tag)
