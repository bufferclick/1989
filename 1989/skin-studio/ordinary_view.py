"""Keep the normal player-camera view for human likeness review, not a pass
based on a coloured blob. Only run on the foreground disposable signed game.
No scene observer, forced enemy pose, layer filter, AI edit or camera placement.
"""
import io,re,time
from PIL import Image


def record(r,p,intro,label):
    assert label in ('dio','hierophant') and r.shell('getprop','ro.kernel.qemu')=='1'
    pid=r.shell('pidof',p);assert re.fullmatch(r'\d+',pid)
    # Enter from the positively matched Pause screen, and observe the same
    # bounded sequence of ordinary inputs for each pick. Keep even misses.
    intro.tap(p,945,493);intro.frame(p,label+'-resume',intro.HUD,intro.STICK)
    samples=[]
    with Image.open(intro.HUD) as src:ref=src.convert('L')
    t=time.monotonic()
    for i in range(15):
        data=r.base.snap(p);assert data and r.shell('pidof',p)==pid,'Game left the foreground'
        path=r.OUT/f'play-{label}-{i:02d}.jpg'
        with Image.open(io.BytesIO(data)) as frame:
            assert frame.size==(1440,720);frame.convert('RGB').save(path,quality=91)
        hud=r.base.labels_match(data,ref,intro.STICK);samples.append(dict(frame=path.name,elapsed=round(time.monotonic()-t,2),hud=bool(hud)))
        if hud and i in (2,4,7,10):r.shell('input','swipe','858','304','942','304','420')
        if hud and i in (5,9):r.shell('input','swipe','210','522','210','488','750')
        time.sleep(.4)
    assert sum(s['hud'] for s in samples)>=2,'Too few ordinary gameplay frames to review'
    return dict(camera='normal player',pid=int(pid),samples=samples,likeness='requires visual review')
