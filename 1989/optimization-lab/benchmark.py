"""A/B/B/A with the released Performance Stats pack in both builds. No injected mods, root,
thermal controls or synthetic FPS. Start each take from the same Day 1 HUD on the same AVD.
Bench trace timestamps are from the Stats meter itself; tap -> observed Pause is a separate upper bound.
"""
import io, json, os, re, subprocess, sys, time, traceback, zipfile
from pathlib import Path
from PIL import Image, ImageOps
from metrics import summarize
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'mod-studio/ci'),str(ROOT/'world-settings')]
import device_studio as r
from game_settings import meter
from recipe import ASSET, select, read
from render_budget import mobile_budget
from hashlib import sha256

P=r.COPY; GO='GrannyOptimized'; STAT='Performance-Stats'; ROW=GO+', By bufferclick'; OUT=r.OUT

def fields(apk):
    with zipfile.ZipFile(apk) as z: parts,_=select(z.read(ASSET),re.compile('globalgamemanagers'))
    sf=read(parts['globalgamemanagers']);return {o.type.name:o.read_typetree() for o in sf.objects.values() if o.type.name in ('QualitySettings','PlayerSettings')}

def cap_label(raw):
    # Read the game label, not a commanded target or PlayerPrefs. Store the exact capture too.
    im=Image.open(io.BytesIO(raw)).convert('L').crop((846,312,1205,365));texts=[]
    for gray in (im,im.point(lambda v:255 if v>163 else 0),im.point(lambda v:255 if v>115 else 0)):
        buf=io.BytesIO();ImageOps.invert(gray).resize((gray.width*3,gray.height*3),Image.Resampling.LANCZOS).save(buf,'PNG');text=subprocess.run(['tesseract','stdin','stdout','--psm','7'],input=buf.getvalue(),capture_output=True,check=True).stdout.decode(errors='replace').strip();texts.append(text)
        if re.search(r'uncap|unlimit|no\s*(?:cap|limit)|infinite|unbound|unlock|\boff\b',text,re.I):return 'uncapped',text
        m=re.search(r'\(\s*(\d{2,3})\s*\)',text)
        if m:return 'finite '+m[1],text
    return 'unread',str(texts)[:170]

def take(intro,label):
    r.base.start(P,r.STATS_ACTIVITY);r.base.get_frame(P,label+'-title.png',r.base.REFS/'before-play.png',r.base.TITLE)
    intro.tap(P,340,390);options=r.base.REFS/'after-play-8s.png';boxes=((1170,628,1393,687),(626,25,827,67))
    intro.frame(P,label+'-options',options,boxes);intro.tap(P,870,240);vis=r.base.REFS/'after-visuals.png';vbox=((60,36,217,82),(621,24,831,72))
    intro.frame(P,label+'-visuals',vis,vbox);endpoints=[]
    for side,x in [('right',1125),('left',921)]:
        # Tapping the rail, rather than a blind outside coordinate, sets the stock slider.
        r.shell('input','swipe','1005','384',str(x),'384','500');intro.tap(P,x,384);time.sleep(1.25)
        raw=intro.frame(P,label+'-limit-'+side,vis,vbox);mode,txt=cap_label(raw);endpoints.append((mode,txt,x))
        print('::notice title=Visuals FPS limit::'+json.dumps([label,side,mode,txt]),flush=True)
        if mode=='uncapped':break
    mode,txt,x=endpoints[-1]
    if mode!='uncapped':
        finite=[v for v in endpoints if v[0].startswith('finite ')]
        if not finite:raise ValueError(('Cannot identify the FPS setting',endpoints))
        mode,txt,x=max(finite,key=lambda v:int(v[0].split()[1]));intro.tap(P,x,384);time.sleep(1)
        assert cap_label(intro.frame(P,label+'-limit-active',vis,vbox))[0]==mode
    intro.tap(P,130,65);intro.frame(P,label+'-back',options,boxes);intro.tap(P,1280,657);ref,regions,point=intro.SPECS['tips'];intro.frame(P,label+'-tips',ref,regions);time.sleep(1);intro.tap(P,*point)
    intro.frame(P,label+'-hud',intro.HUD,intro.STICK);pid=r.shell('pidof',P);assert re.fullmatch(r'\d+',pid);time.sleep(4)
    # Fixed-duration, no screen capture, OCR, interaction or recorder during the timing window.
    r.shell('logcat','-c');time.sleep(24)
    log=r.adb('logcat','-d','-v','raw','--pid',pid,'RotoBench:D','*:S');stamps=[int(n) for line in log.splitlines() if re.fullmatch(r'(?:\d{8,}\s*)+',line.strip()) for n in line.split()];result=summarize(stamps)
    (OUT/(label+'-timestamps.json')).write_text(json.dumps(stamps)+'\n');result['displayed']=meter(P,label+'-meter.png');result.update(limit=mode,limitText=txt)
    # Clock includes adb injection, capture and detection. It is NOT touch-to-photon latency.
    bounds=[]
    for i in range(3):
        assert r.base.foreground()==P;t=time.monotonic();r.shell('input','tap','63','60');intro.frame(P,f'{label}-{i}-pause',intro.PAUSE,intro.OPTIONS);bounds.append(round((time.monotonic()-t)*1000,1));intro.tap(P,945,493);intro.frame(P,f'{label}-{i}-resume',intro.HUD,intro.STICK)
    assert r.shell('pidof',P)==pid;result['pauseObservedMs']=bounds;print('::notice title=Stats '+label+'::'+json.dumps(result),flush=True);return result

def run():
    assert r.M=='app.buffer.n1989.player' and r.shell('getprop','ro.kernel.qemu')=='1';r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home();r.own('0 mods loaded')
    for mode in ('wifi','data'):r.shell('svc',mode,'disable')
    r.shell('setprop','log.tag.RotoBench','DEBUG');intro=r.intro_tools();original=fields(r.APK);expected={k:mobile_budget(k,v) for k,v in original.items()};results={};signs={}
    for name in (STAT,GO):
        f=ROOT/'mods'/(name+'.roto');r.ui.push(f,f.name);r.add(f.name)
    for label,enabled,rebuild in [('A1',False,True),('B1',True,True),('B2',True,False),('A2',False,True)]:
        if rebuild:
            r.home();r.click(ROW+(', Off' if enabled else ', In use'));r.click('Turn on' if enabled else 'Turn off');r.own(r.count(2 if enabled else 1));r.ui.tap(r.tap_sign(2 if enabled else 1,'Install' if label=='A1' else 'Update'));r.opened_game(P)
            f=r.installed_copy(P);ident=r.identity(f);assert ident['launcher']==r.STATS_ACTIVITY and fields(f)==(expected if enabled else original)
            with zipfile.ZipFile(f) as z:lines=z.read('assets/1989-game.properties').decode().splitlines();assert 'meter=true' in lines and ('optimized='+str(enabled).lower()) in lines
            signs[label]=dict(apk=ident['sha256'],signer=ident['signerSha256'])
        results[label]=take(intro,label)
    assert len({v['limit'] for v in results.values()})==1 and len({tuple(v['signer']) for v in signs.values()})==1
    doc=dict(player=r.sha256(r.MANAGER),pack=r.sha256(ROOT/'mods'/(GO+'.roto')),stats=r.sha256(ROOT/'mods'/(STAT+'.roto')),source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']),scope='API 34 software-rendered AVD. Same Performance Stats pack and FPS setting; each take starts at Day 1. Thermal and physical touch latency not measured.',conditions=results,signs=signs,restored=True)
    (OUT/'benchmark.json').write_text(json.dumps(doc,indent=2)+'\n');print('::notice title=GrannyOptimized benchmark::'+json.dumps(doc,separators=(',',':')),flush=True)

if __name__=='__main__':
    try:run()
    except Exception:
        print('::error title=Render budget benchmark::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-2100:],flush=True);raise
