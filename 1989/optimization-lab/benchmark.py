"""A/B/B/A with the released Performance Stats pack in both builds. No injected mods, root,
thermal controls or synthetic FPS. Start each take from the same Day 1 HUD on the same AVD.
Bench trace timestamps are from the Stats meter itself; tap -> observed Pause is a separate upper bound.
"""
import io, json, os, re, sys, time, traceback, zipfile
from pathlib import Path
from PIL import Image
from metrics import summarize
from limit_label import read_limit
from opponent import GRANNY, granny_on
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'mod-studio/ci'),str(ROOT/'world-settings')]
import device_studio as r
from game_settings import meter
from recipe import ASSET, select, read
from render_budget import mobile_budget
from signed_defaults import quiet_player

P=r.COPY; GO='GrannyOptimized'; STAT='Performance-Stats'; ROW=GO+', By bufferclick'; OUT=r.OUT

def fields(apk):
    with zipfile.ZipFile(apk) as z: parts,_=select(z.read(ASSET),re.compile('globalgamemanagers'))
    sf=read(parts['globalgamemanagers']);return {o.type.name:o.read_typetree() for o in sf.objects.values() if o.type.name in ('QualitySettings','PlayerSettings')}

def take(intro,label,cold_pid=None):
    if cold_pid is None:  # Historical editions did not separately witness the installer launch.
        r.base.start(P,r.STATS_ACTIVITY);r.base.get_frame(P,label+'-title.png',r.base.REFS/'before-play.png',r.base.TITLE)
    time.sleep(2);intro.tap(P,340,390);options=r.base.REFS/'after-play-8s.png';boxes=((1170,628,1393,687),(626,25,827,67))
    # Keep BOTH original markers, including the entire Continue button. A visible
    # heat reading is not allowed to obscure it, even at the smaller render scale.
    try:
        _,scores=r.base.get_frame(P,label+'-options.png',options,boxes)
        if cold_pid is not None:
            # A bright native title after the Stats timeout isn't a routed take.
            # Read only after the ordinary first Play; never send it again.
            from focused_title import read
            handoff=read(r,str(cold_pid))
    except (RuntimeError,AssertionError):
        if cold_pid is not None:
            from cold_launch import record_stop
            record_stop(r,P,label,'cold-play')
        raise
    print('::notice title=Stock Options lettering::'+json.dumps({'take':label,'continue':scores[0],'heading':scores[1]}),flush=True)
    time.sleep(1);intro.tap(P,870,240);vis=r.base.REFS/'after-visuals.png';vbox=((60,36,217,82),(621,24,831,72))
    intro.frame(P,label+'-visuals',vis,vbox);time.sleep(1);intro.tap(P,1126,384);time.sleep(1)
    raw=intro.frame(P,label+'-limit-active',vis,vbox);txt,score=read_limit(Image.open(io.BytesIO(raw)))
    assert txt=='FPS Limit (144)',(txt,score)
    mode='finite 144';print('::notice title=Visuals FPS limit::'+json.dumps([label,txt,score]),flush=True)
    intro.tap(P,130,65);back=intro.frame(P,label+'-back',options,boxes)
    # Normal difficulty otherwise lets the opponent end the idle run during Stats OCR.
    # Set the same stock checkbox on every take, even after an in-place rebuild.
    if granny_on(Image.open(io.BytesIO(back))):
        intro.tap(P,*GRANNY);time.sleep(1)
    ready=intro.frame(P,label+'-opponent-off',options,boxes)
    assert not granny_on(Image.open(io.BytesIO(ready))), 'Granny is still on before Continue'
    intro.tap(P,1280,657);ref,regions,point=intro.SPECS['tips'];intro.frame(P,label+'-tips',ref,regions);time.sleep(1);intro.tap(P,*point)
    intro.frame(P,label+'-hud',intro.HUD,intro.STICK);pid=r.shell('pidof',P);assert re.fullmatch(r'\d+',pid)
    if cold_pid is not None:assert int(pid)==cold_pid, 'Measured HUD is not in the verified cold process'
    time.sleep(4)
    # Fixed-duration, no screen capture, OCR, interaction or recorder during the timing window.
    r.shell('logcat','-c');time.sleep(24)
    log=r.adb('logcat','-d','-v','raw','--pid',pid,'RotoBench:D','*:S');stamps=[int(n) for line in log.splitlines() if re.fullmatch(r'(?:\d{8,}\s*)+',line.strip()) for n in line.split()];result=summarize(stamps)
    (OUT/(label+'-timestamps.json')).write_text(json.dumps(stamps)+'\n');result['displayed']=meter(P,label+'-meter.png');result.update(grannyEnabled=False,limit=mode,limitText=txt,captionIoU=score,optionsIoU=dict(heading=scores[1],continueButton=scores[0]))
    if cold_pid is not None:result['firstPlayOutput']=handoff
    # Clock includes adb injection, capture and detection. It is NOT touch-to-photon latency.
    bounds=[]
    for i in range(3):
        intro.frame(P,f'{label}-{i}-before-pause',intro.HUD,intro.STICK)
        assert r.base.foreground()==P;t=time.monotonic();r.shell('input','tap','63','60');intro.frame(P,f'{label}-{i}-pause',intro.PAUSE,intro.OPTIONS);bounds.append(round((time.monotonic()-t)*1000,1));intro.tap(P,945,493);intro.frame(P,f'{label}-{i}-resume',intro.HUD,intro.STICK)
    assert r.shell('pidof',P)==pid;result['pauseObservedMs']=bounds;print('::notice title=Stats '+label+'::'+json.dumps(result),flush=True);return result

def run(rehearsal=False):
    expected_host='app.buffer.n1989.player'+('.rehearsal' if rehearsal else '')
    assert r.M==expected_host and r.identity(r.MANAGER)['package']==expected_host and r.shell('getprop','ro.kernel.qemu')=='1';r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home();r.own('0 mods loaded')
    for mode in ('wifi','data'):r.shell('svc',mode,'disable')
    r.shell('setprop','log.tag.RotoBench','DEBUG');intro=r.intro_tools();original=fields(r.APK)
    # Both arms are signed games. Their expected defaults come from stock, never
    # from A1: retain every stock setting other than the built-in quiet playlist.
    assert original.keys()=={'PlayerSettings','QualitySettings'}
    baseline=original | {'PlayerSettings':quiet_player(original['PlayerSettings'])}
    expected={k:mobile_budget(k,v) for k,v in baseline.items()};results={};signs={};launches={}
    guarded=tuple(map(int,r.EDITION.split('.')))>=(26,22)
    if guarded:
        from cold_launch import foreground_pid,start_take
        sys.path[:0]=[str(ROOT/'spawn-build'),str(ROOT/'mod-studio/publish')]
        r.shell('setprop','log.tag.RotoStartup','DEBUG');r.shell('dumpsys','SurfaceFlinger','--timestats','-enable')
    for count,name in enumerate((STAT,GO),1):
        f=ROOT/'mods'/(name+'.roto');r.ui.push(f,f.name);r.add(f.name)
        r.own(r.count(count))  # Files has returned AND the enabled pack is in the library before leaving.
    for label,enabled,rebuild in [('A1',False,True),('B1',True,True),('B2',True,False),('A2',False,True)]:
        if rebuild:
            r.home();r.click(ROW+(', Off' if enabled else ', In use'));r.click('Turn on' if enabled else 'Turn off');r.own(r.count(2 if enabled else 1));r.ui.tap(r.tap_sign(2 if enabled else 1,'Install' if label=='A1' else 'Update'));r.opened_game(P)
            if guarded:prior=foreground_pid(r,P)
            f=r.installed_copy(P);ident=r.identity(f);assert ident['launcher']==r.STATS_ACTIVITY
            actual=fields(f);want=expected if enabled else baseline
            assert actual.keys()==want.keys()
            for kind in want:assert actual[kind]==want[kind],f'{label}: unexpected {kind}'
            with zipfile.ZipFile(f) as z:lines=z.read('assets/1989-game.properties').decode().splitlines();assert 'meter=true' in lines and ('optimized='+str(enabled).lower()) in lines
            signs[label]=dict(apk=ident['sha256'],signer=ident['signerSha256'])
        if guarded:
            launches[label]=start_take(r,intro,P,label,prior if rebuild else launches['B1']['coldPid'],rebuild)
        results[label]=take(intro,label,launches[label]['coldPid'] if guarded else None)
    assert len({v['limit'] for v in results.values()})==1 and len({tuple(v['signer']) for v in signs.values()})==1
    doc=dict(managerPackage=r.M,player=r.sha256(r.MANAGER),pack=r.sha256(ROOT/'mods'/(GO+'.roto')),stats=r.sha256(ROOT/'mods'/(STAT+'.roto')),source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']),scope='API 34 software-rendered AVD. Same Performance Stats pack and FPS setting; each take starts at Day 1 with the stock Granny checkbox off. Thermal and physical touch latency not measured.',conditions=results,signs=signs,restored=True)
    if guarded:doc['launches']=launches
    (OUT/'benchmark.json').write_text(json.dumps(doc,indent=2)+'\n')

if __name__=='__main__':
    try:
        import argparse
        parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--rehearsal',action='store_true');run(parser.parse_args().rehearsal)
    except Exception:
        print('::error title=Render budget benchmark::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-2100:],flush=True);raise
