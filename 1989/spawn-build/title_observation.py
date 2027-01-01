"""Passive Android startup evidence from the disposable room AVD, not a title matcher.

Only emit window/lifecycle states and frame counters; never upload a full logcat or dumpsys.
A resumed activity, a changing surface, or a stock control cannot pass a signed-game check.
"""
import hashlib
import json
import re
import subprocess
import time


def active_surface(stats, pkg, live):
    """TimeStats can retain *destroyed* layers from earlier cold starts. Never take their max."""
    counts = []
    for block in re.split(r'(?m)^\s*layerName\s*=\s*', stats)[1:]:
        name = block.partition('\n')[0].strip()
        if name in live and pkg+'/' in name and 'SurfaceView' in name:
            n = re.search(r'(?m)^\s*totalFrames\s*=\s*(\d+)\s*$', block)
            if n: counts.append((name,int(n[1])))
    return counts[0] if len(counts)==1 else (None,None)


def observe(r, pkg, stage, matched):
    def frames():
        live=set(r.shell('dumpsys','SurfaceFlinger','--list').splitlines())
        return active_surface(r.shell('dumpsys','SurfaceFlinger','--timestats','-dump'),pkg,live)
    try:
        pid = r.shell('pidof',pkg)
    except subprocess.CalledProcessError as e:
        # pidof returns 1 when the process is absent. Preserve the actual
        # foreground/window and surface diagnostics instead of losing them all.
        # Neither a missing process nor a diagnostic can match the title.
        if e.returncode != 1:raise
        pid = ''
    win = re.search(r'mCurrentFocus=([^\n]+)',r.shell('dumpsys','window','displays'))
    lifecycle = []; unity = {}
    if re.fullmatch(r'\d+',pid):
        events = r.adb('logcat','--pid',pid,'-d','-b','events','-v','tag',timeout=12)
        lifecycle = re.findall(r'\bwm_on_(create|start|resume[d]?|pause[d]?|stop|top_resumed_gained|top_resumed_lost)_called\b',events)[-16:]
        log = r.adb('logcat','--pid',pid,'-d','-v','brief','Unity:V','*:S',timeout=12)
        unity = {key:len(re.findall(expression,log,re.I)) for key,expression in (
            ('engineInit',r'Initialize engine version'),('graphicsDevice',r'GfxDevice:'),
            ('focusEvents',r'OnApplicationFocus|windowFocusChanged'),('pauseEvents',r'OnApplicationPause|onPause'))}
    before = frames(); image1 = r.base.snap(pkg); time.sleep(1); image2 = r.base.snap(pkg); after = frames()
    # A missed engine reply and a black frame are different defects. Preserve
    # the original match result; this passive last-frame read is not a tap or
    # an alternative way to pass a failed handoff.
    title_pixels=None
    if not matched and image2:
        from PIL import Image
        with Image.open(r.base.REFS/'before-play.png') as ref:
            title_pixels=r.base.labels_match(image2,ref.convert('L'),r.base.TITLE) or []
    return dict(stage=stage, package=pkg, visibleTitle=matched, lastFrameTitleIoU=title_pixels, pid=pid,
                windowFocus=(None if not win else pkg+'/' in win[1]), foreground=r.base.foreground(),
                lifecycle=lifecycle, unity=unity, surfaceFrames=([before[1],after[1]] if before[0] and before[0]==after[0] else [None,None]),
                frameContentChanged=(None if not image1 or not image2 else image1!=image2),
                lastCaptureSha256=hashlib.sha256(image2).hexdigest() if image2 else None)


def first_dispatch(r, pid):
    """Fixed diagnostic vocabulary; no gesture coordinates or other log text."""
    if not re.fullmatch(r'[1-9]\d*',pid):return []
    lines=r.adb('logcat','--pid',pid,'-d','-v','raw','RotoStartup:D','*:S').splitlines()
    return [s for s in lines if re.fullmatch(r'First dispatch (?:down|up|cancel)(?: (?:ready|focused|playerFocus|handled)=(?:true|false)){4}',s)][-2:]


def record(r, pkg, stage, matched):
    try:
        obs = observe(r,pkg,stage,matched)
        if not matched:obs['firstDispatch']=first_dispatch(r,obs['pid'])
    except Exception as e: obs = dict(stage=stage,package=pkg,visibleTitle=matched,diagnosticUnavailable=type(e).__name__)
    (r.OUT/(stage+'-startup.json')).write_text(json.dumps(obs,indent=2)+'\n')
    print('::notice title=Android title observation::'+json.dumps(obs,separators=(',',':')),flush=True)
