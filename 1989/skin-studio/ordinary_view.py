"""Look for the imported actor through the unmodified player camera. The colour
score only chooses frames for a human to inspect; it never certifies a likeness.
No observer, layer mask, forced encounter, pose, scene-camera or AI change.
"""
import io,json,re,time
from pathlib import Path
from PIL import Image


def costume_score(frame,label):
    w,h=frame.size;assert w==2*h
    patch=frame.convert('RGB').crop((round(w*270/1440),round(h*10/720),round(w*1200/1440),round(h*695/720)));patch.thumbnail((220,160))
    if label=='dio':return sum(r>42 and r>g*1.65 and b>g*1.20 and r>b*.94 for r,g,b in patch.getdata())
    if label=='hierophant':return sum(g>42 and g>r*1.25 and g>b*1.05 for r,g,b in patch.getdata())
    raise ValueError(label)


def ensure_granny(r,p,intro,label):
    # The GSS destination isn't an enemy-enabled switch. Check the actual stock
    # checkbox left behind when GSS closes. Never enable her via preferences.
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'optimization-lab'))
    from opponent import granny_on,GRANNY
    end=time.monotonic()+12;tapped=False
    while time.monotonic()<end:
        raw=intro.frame(p,label+'-enemy-options',r.base.REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)))
        with Image.open(io.BytesIO(raw)) as im:
            if granny_on(im):return
        if not tapped:intro.tap(p,*GRANNY);tapped=True
        time.sleep(.3)
    raise AssertionError('Granny did not switch on in Options')


def record(r,p,intro,label):
    from encounter_clip import film,excerpt
    video=None
    try:
        # ADB swipes and still captures left gaps in the approach to the door.
        # Film the unmodified game camera continuously as well as reading stills.
        with film(r,p,label) as video:result=route(r,p,intro,label)
        result['excerpt']=excerpt(video,r.OUT/('play-'+label+'-encounter.mp4'),lambda im:costume_score(im,label))
        print('::notice title=Ordinary '+label+' encounter window::'+json.dumps(result),flush=True)
        return result
    finally:
        if video is not None:video.unlink(missing_ok=True)


def route(r,p,intro,label):
    assert label in ('dio','hierophant') and r.shell('getprop','ro.kernel.qemu')=='1'
    pid=r.shell('pidof',p);assert re.fullmatch(r'\d+',pid)
    intro.tap(p,945,493);intro.frame(p,label+'-resume',intro.HUD,intro.STICK)
    samples=[]
    with Image.open(intro.HUD) as src:ref=src.convert('L')
    start=time.monotonic()
    # The earlier short pan stayed beside the bed. Walk towards the doorway on
    # the right, try its regular interact action, walk out, then turn back into
    # the landing. Alternate movement and still frames rather than continually
    # moving the camera past an approaching actor. Keep misses and death frames.
    for i in range(45):
        data=r.base.snap(p);assert data and r.shell('pidof',p)==pid,'Game left the foreground'
        path=r.OUT/f'play-{label}-{i:02d}.jpg'
        with Image.open(io.BytesIO(data)) as im:
            assert im.size==(1440,720);score=costume_score(im,label);im.convert('RGB').save(path,quality=91)
        hud=bool(r.base.labels_match(data,ref,intro.STICK));step=i%15;action='wait'
        if hud and score<80:
            if step in (0,8,12):
                action='turn';end=1000 if step==0 or i>=15 else 760;r.shell('input','swipe','868','319',str(end),'319','520')
            elif step in (2,3,6,9,11):
                action='walk';dx,dy=(25,-55) if step<4 else (0,-60);r.shell('input','swipe','209','522',str(209+dx),str(522+dy),'2200')
            elif step in (4,10):action='interact';intro.tap(p,1281,243)
        samples.append(dict(frame=path.name,at=round(time.monotonic()-start,2),hud=hud,pixels=score,next=action));time.sleep(.65)
    (r.OUT/('play-'+label+'-route.json')).write_text(json.dumps(samples,indent=2)+'\n')
    live=[s for s in samples if s['hud']];assert len(live)>=2,'Too few normal gameplay images to review'
    return dict(camera='normal player',pid=int(pid),frames=len(samples),liveFrames=len(live),best=max(live,key=lambda s:s['pixels']),likeness='requires visual review')
