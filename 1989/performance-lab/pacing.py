"""Compare the very same 20x intro with the old shortened Classic Wake clips and the original-length clips.
Count *presented Unity surface buffers*, not vsync callbacks or frames of re-encoded video.
"""
import json,re,sys,time,shlex,threading,statistics,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'intro-lab'))
import importlib.util
spec=importlib.util.spec_from_file_location('intro_checks',Path(sys.path[0])/'device.py')
game=importlib.util.module_from_spec(spec);spec.loader.exec_module(game)

def sample(pkg,stop,stamps):
    layer=None
    while not stop.is_set():
        if layer is None:
            names=[n for n in game.d.shell('dumpsys SurfaceFlinger --list').splitlines() if 'SurfaceView' in n and 'BLAST' in n and pkg in n];layer=names[-1] if names else None
        if layer:
            text=game.d.shell('dumpsys SurfaceFlinger --latency '+shlex.quote(layer))
            fresh=[int(m[1])/1e9 for m in re.finditer(r'(?m)^\s*\d+\s+(\d+)\s+\d+\s*$',text) if 0<int(m[1])<2**62]
            stamps.update(fresh)
            if not fresh:layer=None
        stop.wait(.45)

def take(pkg,name,point,pid):
    now,uptime=game.d.shell('date +%s.%N; cut -d" " -f1 /proc/uptime').split();shift=float(now)-float(uptime)
    stamps=set();stop=threading.Event();t=threading.Thread(target=sample,args=(pkg,stop,stamps));t.start()
    try:r=game.run_take(pkg,name,point,pid)
    finally:stop.set();t.join(10)
    edges={s:t for t,s in r['signals'] if s in ('loaded','control')};points=sorted(v for v in stamps if edges['loaded']<=v+shift<=edges['control']);dur=r['secondsEntryToControl'];assert dur>0
    dt=sorted(1000*(b-a) for a,b in zip(points,points[1:]));result=dict(longestGapMs=round(max(dt),2) if dt else None,over100Ms=sum(t>100 for t in dt),seconds=dur,presents=len(points),intervals=len(dt),earnedFPS=round(len(points)/dur,2),medianMs=round(statistics.median(dt),2) if dt else None,p95Ms=round(dt[int(.95*(len(dt)-1))],2) if dt else None)
    result['intervalMs']=[round(1000*(b-a),2) for a,b in zip(points,points[1:])]
    result['under50ms']=sum(ms<=50 for ms in dt)
    if points:
        result.update(entryToFirstPresentMs=round(1000*(points[0]+shift-edges['loaded']),1),lastPresentToHUDMs=round(1000*(edges['control']-points[-1]-shift),1))
    from wake_views import read
    result['visibleRoomBeforeHUD']=read(game.OUT/r['recording'],r['hud'])
    game.notice(name+' present cadence',result);return result

def main():
    game.OUT.mkdir();game.d.OUT=game.OUT;game.d.install_stock(game.TMP/'granny-legacy-v1.3.3.apk');report={};pkg=game.d.COPY
    for label,apk in [('previous','previous.apk'),('paced','intro-test.apk')]:
        clips=game.verify_clips(game.TMP/'granny-legacy-v1.3.3.apk',game.TMP/apk,label=='previous')
        game.notice(label+' actual bed clip seconds',{c['clip']:c['exported'] for c in clips})
        if label=='paced':assert 'Success' in game.d.adb('uninstall',pkg)
        assert 'Success' in game.d.adb('install',str(game.TMP/apk),timeout=180);game.d.title(pkg,label+'-title.png');pid=game.d.shell('pidof',pkg)
        report[label]={}
        for route in ('fresh','restart'):
            point=game.start_to_tips(pkg,label) if route=='fresh' else game.yes(pkg,label)
            report[label][route]=take(pkg,label+'-'+route,point,pid)
    game.notice('Matched intro presentation comparison',report)
    (game.OUT/'frame-cadence.json').write_text(json.dumps(report,indent=2)+'\n');assert all(v['intervals']>=1 for group in report.values() for v in group.values()),'Too few game presents for a matched measurement'
if __name__=='__main__':
    try:main()
    except Exception:print('::error title=Frame pacing::'+' | '.join(traceback.format_exc(limit=7).splitlines())[-2300:],flush=True);raise
