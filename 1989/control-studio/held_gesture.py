"""Check a real, uninterrupted two-finger gesture in the disposable signed game.
A delivered MotionEvent, a changed posture icon or arbitrary screen motion alone is
not proof of continued walking. Require primary-stick response AND room parallax.
"""
import base64, io, json, math, os, re, sys, time
from pathlib import Path
from PIL import Image, ImageChops


POSTURE=(118,80,211,244)

def posture_mask(image):return image.crop(POSTURE).convert('L').point(lambda p:255 if p>219 else 0,'1')

def agreement(a,b):
    union=ImageChops.logical_or(a,b).histogram()[-1]
    return ImageChops.logical_and(a,b).histogram()[-1]/union if union else 0.

def crouched(mask,standing):
    # The lower figure keeps its feet in place. Neither the blank animation
    # transition nor a translated standing figure is a crouch control.
    b,s=mask.getbbox(),standing.getbbox()
    if not b or not s:return False
    return (.35*standing.histogram()[-1]<mask.histogram()[-1]<.9*standing.histogram()[-1] and
            b[1]>s[1]+20 and abs(b[3]-s[3])<=12 and abs((b[0]+b[2])-(s[0]+s[2]))<=16 and agreement(mask,standing)<.67)


def live_references(r,pkg,intro):
    with Image.open(intro.HUD) as image:
        hud=image.convert('L');standing=posture_mask(image)
    assert standing.histogram()[-1]>180
    frames={}
    for name in ('soloStand','soloCrouch','soloCrouchStill','soloRestored'):
        if name in ('soloCrouch','soloRestored'):intro.tap(pkg,164,166)
        if name=='soloCrouchStill':time.sleep(.85)
        prior=None;end=time.monotonic()+14
        while time.monotonic()<end:
            raw=r.base.snap(pkg);assert raw, 'Left signed game during one-finger posture control'
            with Image.open(io.BytesIO(raw)) as image:
                assert image.size==(1440,720);frame=image.convert('RGB');mask=posture_mask(frame)
            ok=crouched(mask,standing) if name.startswith('soloCrouch') else agreement(mask,standing)>.8
            if ok and r.base.labels_match(raw,hud,(intro.STICK[0],)):
                if prior is not None and agreement(mask,prior)>.95:
                    frames[name]=frame;(r.OUT/('held-'+name+'.png')).write_bytes(raw);break
                prior=mask
            else:prior=None
            time.sleep(.3)
        else:
            (r.OUT/('held-'+name+'-unmatched.png')).write_bytes(raw)
            raise ValueError('One-finger control did not settle: '+name)
    return frames


def room_transform(before,after):
    """Follow static world features in the bedroom, excluding the complete HUD.
    Moving forward towards the back wall expands tracked features. A
    change in brightness, UI animation, icon flip or a constant pan is not that.
    """
    import cv2, numpy as np
    gray=lambda im:np.asarray(im.convert('L'))
    a,b=gray(before),gray(after);mask=np.zeros_like(a);mask[156:523,360:1135]=255
    corners=cv2.goodFeaturesToTrack(a,240,.012,7,mask=mask)
    if corners is None or len(corners)<30:raise ValueError('Too few trackable room details')
    target,ok,_=cv2.calcOpticalFlowPyrLK(a,b,corners,None)
    source,back,_=cv2.calcOpticalFlowPyrLK(b,a,target,None)
    valid=(ok.ravel()>0)&(back.ravel()>0)&(np.linalg.norm((corners-source)[:,0],axis=1)<1.25)
    if valid.sum()<24:raise ValueError('Too few stable room features')
    affine,inliers=cv2.estimateAffinePartial2D(corners[valid],target[valid],method=cv2.RANSAC,ransacReprojThreshold=2.2)
    if affine is None or inliers.sum()<20:raise ValueError('No consistent wall movement')
    return affine,int(inliers.sum())


def horizontal_look(frames):
    """Track adjacent views from the real DOWN while a finger stays down. Stop
    only after independently matched world features establish a directional
    pan. Failing to track an initial view is NOT a successful look. This is
    for the positive look control, not for deciding a button-owned drag passed.
    """
    import numpy as np
    transforms=np.eye(3);center=np.array([720.,360.,1.]);dxs=[];inliers=[]
    for i,(a,b) in enumerate(zip(frames,frames[1:]),1):
        try:affine,n=room_transform(a,b)
        except ValueError as e:raise ValueError(f'Lost world features before confirming look at segment {i}: {e}') from e
        matrix=np.vstack([affine,[0.,0.,1.]])
        dxs.append(float((matrix@center)[0]-center[0]));inliers.append(n);transforms=matrix@transforms
        dx,dy=(transforms@center-center)[:2]
        # Require two real increments in one direction, not a single twitch,
        # a brightness change, a posture transition or uncorrelated patches.
        same=sum((d>1 if dx>0 else d< -1) for d in dxs)
        if same>=2 and abs(dx)>6 and abs(dy)<abs(dx):
            return dict(pixels=round(abs(float(dx)),3),dx=round(float(dx),3),dy=round(float(dy),3),segments=i,minInliers=min(inliers))
    raise ValueError('No sustained horizontal camera response: '+str(dxs))


def room_scale(before,after):
    affine,n=room_transform(before,after);return round(math.hypot(*affine[:,0]),5),n


def start_room(r, pkg, intro):
    """Set the stock opponent checkbox off, then positively open and resume Pause.
    A visible stick during the wake animation isn't proof that input is live yet.
    No layout, difficulty, save file or game clock is edited by the instrument.
    """
    root=Path(__file__).resolve().parents[1]
    sys.path[:0]=[str(root/d) for d in ('game-settings','optimization-lab')]
    from day_one import start_from_options
    intro.tap(pkg,340,390);state=start_from_options(r,pkg,intro,'held',granny=False)
    assert state['granny'] is False
    intro.frame(pkg,'held-before-pause',intro.HUD,intro.STICK);intro.tap(pkg,63,60);intro.frame(pkg,'held-controls-live',intro.PAUSE,intro.OPTIONS)
    intro.tap(pkg,945,493);intro.frame(pkg,'held-resumed',intro.HUD,intro.STICK)


def posture_readback(frames):
    masks={};areas={};box=POSTURE
    for name,image in frames.items():
        mask=posture_mask(image)
        masks[name]=mask;areas[name]=mask.histogram()[-1]
    print('::notice title=Posture pixels::'+json.dumps(areas),flush=True)
    if min(areas.values())<180:
        for name in ('soloStand','soloCrouch','still','crouch','moving'):
            b=io.BytesIO();im=frames[name].crop(box).convert('L');im.thumbnail((58,102));im.save(b,'JPEG',quality=52)
            print('::notice title=Observed posture crop::'+name+' '+base64.b64encode(b.getvalue()).decode(),flush=True)
        raise ValueError('No visible posture indicator: '+str(areas))
    return masks


def install_probe(*, reviewed=False):
    import device_studio as r
    assert r.shell('getprop','ro.kernel.qemu')=='1' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
    if reviewed:
        import hashlib
        ticket=json.loads((Path(__file__).resolve().parents[1]/'mod-studio/publish/public-issue.json').read_bytes())
        assert r.M=='app.buffer.n1989.player' and r.EDITION==ticket['edition']=='26.23'
        assert hashlib.sha256(r.MANAGER.read_bytes()).hexdigest()==ticket['apkSha256']
    else:assert r.M.endswith('.rehearsal')
    assert 'Success' in r.adb('install','-t',Path(os.environ['RUNNER_TEMP'])/'input-check.apk')


def check_held(pkg,intro):
    import device_studio as r
    from layout_vision import white_disk
    probe='app.buffer.n1989.inputcheck'
    assert r.M.endswith('.rehearsal') and pkg==r.COPY and r.base.foreground()==pkg and r.shell('getprop','ro.kernel.qemu')=='1'
    pid=r.shell('pidof',pkg);assert re.fullmatch(r'\d+',pid)
    try:
        frames=live_references(r,pkg,intro)
        # Counts gate the fixture's timing only. The independent full silhouettes,
        # disk centres and room flow are still checked in Python on retained frames.
        areas={k:str(posture_mask(frames[k]).histogram()[-1]) for k in ('soloStand','soloCrouch')}
        out=r.adb('shell','am','instrument','-w','-e','standing',areas['soloStand'],'-e','crouched',areas['soloCrouch'],probe+'/.HeldGesture',timeout=110)
        assert 'INSTRUMENTATION_CODE: -1' in out,out
        assert r.base.foreground()==pkg and r.shell('pidof',pkg)==pid
        for name in ('idle','still','walk','crouch','reverse','moving','released'):
            raw=r.ui.adb('exec-out','run-as',probe,'cat','files/'+name+'.png')
            (r.OUT/('held-'+name+'.png')).write_bytes(raw)
            with Image.open(io.BytesIO(raw)) as im:
                assert im.size==(1440,720);frames[name]=im.convert('RGB')
    finally:r.adb('uninstall',probe)
    centres={k:white_disk(v)['center'] for k,v in frames.items()}
    cx,cy=centres['still'];assert math.dist((210,522),(cx,cy))<8
    print('::notice title=Held stick centers::'+json.dumps(centres),flush=True)
    poses=posture_readback(frames)
    standing={k:round(agreement(poses['still'],m),3) for k,m in poses.items()}
    idle=room_scale(frames['idle'],frames['still']);stationary=room_scale(frames['soloCrouch'],frames['soloCrouchStill']);forward=room_scale(frames['crouch'],frames['moving'])
    metrics=dict(grannyEnabled=False,centres=centres,standingOverlap=standing,idleScaleAndInliers=idle,stationaryCrouchScaleAndInliers=stationary,heldForwardScaleAndInliers=forward,
                 scope='One API 34 emulator, stock Day 1 HUD with the opponent checkbox off. No touch latency or physical device performance measurement.')
    (r.OUT/'held-gesture.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print('::notice title=Held movement measurements::'+json.dumps(metrics),flush=True)
    assert all(abs(x-cx)<9 for x,y in centres.values()),metrics
    assert centres['walk'][1]<cy-5 and centres['crouch'][1]<cy-5 and centres['moving'][1]<cy-5 and centres['reverse'][1]>cy+5,metrics
    assert math.dist(centres['released'],(cx,cy))<6 and standing['walk']>.80 and standing['crouch']<.67,metrics
    assert min(standing[k] for k in ('soloStand','soloRestored'))>.8 and standing['soloCrouch']<.67,metrics
    assert min(agreement(poses['soloCrouch'],poses[k]) for k in ('crouch','reverse','moving','released'))>.8,metrics
    assert forward[0]-1>max(.003,3*max(abs(1-idle[0]),abs(1-stationary[0]))+.002),('Could not establish continuing movement while crouched',metrics)
    print('::notice title=Walking through a second-finger crouch::'+json.dumps(metrics),flush=True)
