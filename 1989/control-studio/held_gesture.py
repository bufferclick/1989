"""Check a real, uninterrupted two-finger gesture in the disposable signed game.
A delivered MotionEvent, a changed posture icon or arbitrary screen motion alone is
not proof of continued walking. Require primary-stick response AND room parallax.
"""
import io, json, math, os, re
from pathlib import Path
from PIL import Image, ImageChops


def posture(im):
    label=im.convert('L').crop((118,80,211,244)).point(lambda p:255 if p>219 else 0,'1')
    if label.histogram()[-1]<180:raise ValueError('No visible posture indicator')
    return label


def agreement(a,b):
    return ImageChops.logical_and(a,b).histogram()[-1]/ImageChops.logical_or(a,b).histogram()[-1]


def room_scale(before,after):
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
    return round(math.hypot(*affine[:,0]),5),int(inliers.sum())


def install_probe():
    import device_studio as r
    assert r.M.endswith('.rehearsal') and r.shell('getprop','ro.kernel.qemu')=='1'
    assert 'Success' in r.adb('install','-t',Path(os.environ['RUNNER_TEMP'])/'input-check.apk')


def check_held(pkg):
    import device_studio as r
    from layout_vision import white_disk
    probe='app.buffer.n1989.inputcheck'
    assert r.M.endswith('.rehearsal') and pkg==r.COPY and r.base.foreground()==pkg and r.shell('getprop','ro.kernel.qemu')=='1'
    pid=r.shell('pidof',pkg);assert re.fullmatch(r'\d+',pid)
    try:
        out=r.adb('shell','am','instrument','-w',probe+'/.HeldGesture',timeout=65)
        assert 'INSTRUMENTATION_CODE: -1' in out,out
        assert r.base.foreground()==pkg and r.shell('pidof',pkg)==pid
        frames={}
        for name in ('idle','still','walk','crouch','reverse','moving','released'):
            raw=r.ui.adb('exec-out','run-as',probe,'cat','files/'+name+'.png')
            (r.OUT/('held-'+name+'.png')).write_bytes(raw)
            with Image.open(io.BytesIO(raw)) as im:
                assert im.size==(1440,720);frames[name]=im.convert('RGB')
    finally:r.adb('uninstall',probe)
    centres={k:white_disk(v)['center'] for k,v in frames.items()}
    cx,cy=centres['still'];assert math.dist((210,522),(cx,cy))<8
    poses={k:posture(v) for k,v in frames.items()}
    standing={k:round(agreement(poses['still'],m),3) for k,m in poses.items()}
    idle=room_scale(frames['idle'],frames['still']);forward=room_scale(frames['crouch'],frames['moving'])
    metrics=dict(centres=centres,standingOverlap=standing,idleScaleAndInliers=idle,heldForwardScaleAndInliers=forward,
                 scope='One API 34 emulator, original Day 1 HUD. No touch latency or physical device performance measurement.')
    (r.OUT/'held-gesture.json').write_text(json.dumps(metrics,indent=2)+'\n')
    assert all(abs(x-cx)<9 for x,y in centres.values()),metrics
    assert centres['walk'][1]<cy-5 and centres['crouch'][1]<cy-5 and centres['moving'][1]<cy-5 and centres['reverse'][1]>cy+5,metrics
    assert math.dist(centres['released'],(cx,cy))<6 and standing['walk']>.80 and standing['crouch']<.67,metrics
    assert min(agreement(poses['crouch'],poses[k]) for k in ('reverse','moving','released'))>.8,metrics
    assert forward[0]-1>max(.003,3*abs(1-idle[0])+.002),('Could not establish continuing movement while crouched',metrics)
    print('::notice title=Walking through a second-finger crouch::'+json.dumps(metrics),flush=True)
