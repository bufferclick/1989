"""Passive Android startup evidence from the disposable room AVD, not a title matcher.

Only emit window/lifecycle states and frame counters; never upload a full logcat or dumpsys.
A resumed activity, a changing surface, or a stock control cannot pass a signed-game check.
"""
import hashlib
import json
import re
import time


def frame_count(stats, pkg):
    """SurfaceFlinger tracks cumulative delivered buffers per layer (not CPU/UI-loop ticks)."""
    counts = []
    for block in re.split(r'(?m)^\s*layerName\s*=\s*', stats)[1:]:
        name = block.partition('\n')[0]
        if pkg+'/' in name and 'SurfaceView' in name:
            n = re.search(r'(?m)^\s*totalFrames\s*=\s*(\d+)\s*$', block)
            if n: counts.append(int(n[1]))
    return max(counts) if counts else None


def observe(r, pkg, stage, matched):
    def frames():return frame_count(r.shell('dumpsys','SurfaceFlinger','--timestats','-dump'),pkg)
    pid = r.shell('pidof',pkg)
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
    return dict(stage=stage, package=pkg, visibleTitle=matched, pid=pid,
                windowFocus=(None if not win else pkg+'/' in win[1]), foreground=r.base.foreground(),
                lifecycle=lifecycle, unity=unity, surfaceFrames=[before,after],
                frameContentChanged=(None if not image1 or not image2 else image1!=image2),
                lastCaptureSha256=hashlib.sha256(image2).hexdigest() if image2 else None)


def record(r, pkg, stage, matched):
    try: obs = observe(r,pkg,stage,matched)
    except Exception as e: obs = dict(stage=stage,package=pkg,visibleTitle=matched,diagnosticUnavailable=type(e).__name__)
    (r.OUT/(stage+'-startup.json')).write_text(json.dumps(obs,indent=2)+'\n')
    print('::notice title=Android title observation::'+json.dumps(obs,separators=(',',':')),flush=True)
