"""Boundaries of a benchmark cold start. No retry, setting change, or synthetic Unity focus.

A foreground package may still be on its first fade frame. Do not kill an
unobserved installer launch and count the next activity as its successful handoff.
"""
import json
import re
import subprocess
import time


OPTIONS = ((1170,628,1393,687),(626,25,827,67))
LAUNCHERS = {'com.google.android.apps.nexuslauncher','com.android.launcher3'}


def foreground_pid(r, pkg):
    assert r.base.foreground()==pkg, 'Signed game is not in the foreground'
    pid=r.shell('pidof',pkg)
    assert re.fullmatch(r'[1-9]\d*',pid), 'Expected one running game process'
    return int(pid)


def start_take(r, intro, pkg, take, prior_pid, rebuilt):
    """Return only after a normal, unmodified title in a *different* process."""
    def title(label):
        r.base.get_frame(pkg,label+'.png',r.base.REFS/'before-play.png',r.base.TITLE,detect_home=True)
    stage='installer-title' if rebuilt else 'live-hud'
    try:
        assert foreground_pid(r,pkg)==prior_pid
        if rebuilt:
            title(take+'-installer-title')
            stage='installer-play';intro.tap(pkg,340,390)
            intro.frame(pkg,take+'-installer-options',r.base.REFS/'after-play-8s.png',OPTIONS)
        else:
            # B2 starts from the live game measured in B1, not an old task or a rebuild.
            intro.frame(pkg,take+'-before-cold',intro.HUD,intro.STICK)
        assert foreground_pid(r,pkg)==prior_pid, 'Process changed before leaving the interactive game'
        # Background a *working* game before the intentional process stop. Do NOT
        # Home/return to rescue a dim title or send a second Play on a missed tap.
        stage='leave-game';r.shell('input','keyevent','KEYCODE_HOME')
        deadline=time.monotonic()+15
        while r.base.foreground() not in LAUNCHERS:
            if time.monotonic()>=deadline:raise RuntimeError('Android did not return to Home before the cold start')
            time.sleep(.25)
        stage='cold-title';r.base.start(pkg,r.STATS_ACTIVITY);title(take+'-title')
        cold=foreground_pid(r,pkg);assert cold!=prior_pid, 'Cold take reused the preceding process'
    except (RuntimeError,AssertionError,subprocess.SubprocessError):
        # Counters only; diagnosis may not promote the failed take to a pass.
        record_stop(r,pkg,take,stage)
        raise
    return dict(fromScreen='installer-options' if rebuilt else 'prior-hud',fromPid=prior_pid,coldPid=cold)


def record_stop(r,pkg,take,stage):
    try:
        from title_observation import observe,first_dispatch
        from read_game_frame import stopped_title
        obs=observe(r,pkg,take+'-'+stage,False)
        pid=obs['pid'];obs.update(loadingSignals=[],firstDispatch=first_dispatch(r,pid),titleMatchedBeforeTap=stage in ('cold-play','installer-play'))
        if re.fullmatch(r'\d+',pid):
            lines=r.adb('logcat','--pid',pid,'-d','-v','raw','RotoStartup:D','*:S').splitlines()
            allowed={'Loading caption attached','Loading caption revealed scene','Loading strip attached','Title listener running','Native Play branch active','Native title located','Native title confirmed','Play branch signalled','Play branch ready','Fail open without Play signal'}
            obs['loadingSignals']=[s for s in lines if s in allowed or re.fullmatch(r'Focused title output(?: \d{1,20}){3}',s)][-10:]
        (r.OUT/(take+'-'+stage+'-startup.json')).write_text(json.dumps(obs,indent=2)+'\n')
        print('::notice title=Benchmark launch stage::'+json.dumps(obs,separators=(',',':')),flush=True)
        if stage.endswith('title'):stopped_title(r,take+'-'+stage)
    except Exception as err:
        print('::notice title=Benchmark launch diagnostic unavailable::'+type(err).__name__,flush=True)
