"""Cold-launch both installations, verify PlayerSettings and compare visible
Unity branding and actual stock credit artwork against both screen recordings. No clocks changed; no data cleared.
"""
import json,os,re,subprocess,sys,time,traceback,zipfile
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'1989/mod-studio/ci'))
import device_studio as r
from recipe import ASSET,select,read
from compare_video import get_ffmpeg_exe

def playlist(file):
    with zipfile.ZipFile(file) as z: banks,_=select(z.read(ASSET),re.compile(r'globalgamemanagers(?:\.assets)?'))
    sf=read(banks['globalgamemanagers']);sprites=read(banks['globalgamemanagers.assets']);o,=[o for o in sf.objects.values() if o.type.name=='PlayerSettings'];s=o.read_typetree();return (s['m_ShowUnitySplashScreen'],s['m_ShowUnitySplashLogo'],[(sprites.objects[v['logo']['m_PathID']].peek_name(),v['duration']) for v in s['m_SplashScreenLogos']])

def android_flag(file):
    import os
    tool=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0/aapt'
    tree=subprocess.check_output([tool,'dump','xmltree',file,'AndroidManifest.xml'],text=True)
    val,=re.findall(r'android:name[^\n]*="unity[.]splash-enable"[^\n]*\n[^\n]*android:value[^\n]*=\(type 0x12\)0x([0-9a-f]+)',tree)
    return int(val,16)!=0

def capture(pkg,activity,label,*,tap_on_ready=False):
    # Record the *same* cold launch on which the immediate first Play is tested.
    # In particular, don't kill the game a second time after the recording and
    # attribute a later launch's tap to the caption we saw on the first one.
    r.shell('am','force-stop',pkg)
    if tap_on_ready:
        r.shell('setprop','log.tag.RotoStartup','DEBUG');r.adb('logcat','-c');r.shell('dumpsys','SurfaceFlinger','--timestats','-enable')
    remote='/sdcard/1989-boot-'+label+'.mp4';local=r.OUT/('boot-'+label+'.mp4')
    proc=subprocess.Popen(['adb','shell','screenrecord','--size','720x360','--bit-rate','2500000','--time-limit','110',remote]);time.sleep(1)
    tap=None;pid=None;started=time.monotonic();timing={}
    try:
        if tap_on_ready:
            tap=subprocess.Popen(['adb','shell',"logcat -v raw -m 1 -e '^Play branch ready$' -s RotoStartup:D '*:S' && input tap 340 390"],stdout=subprocess.PIPE,text=True)
        # Already force-stopped, so only start the ordinary launcher intent here.
        assert 'Status: ok' in r.adb('shell','am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000','-n',pkg+'/'+activity,timeout=100)
        if tap is None:
            r.base.get_frame(pkg,label+'-menu.png',r.base.REFS/'before-play.png',r.base.TITLE,detect_home=pkg==r.GAME);timing['matchedTitle']=round(time.monotonic()-started,3)
        else:
            pid=r.shell('pidof',pkg)
            log=tap.communicate(timeout=75)[0];assert tap.returncode==0 and 'Play branch ready' in log
            timing['readyAndTap']=round(time.monotonic()-started,3)
            r.base.get_frame(pkg,label+'-first-play.png',r.base.REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)))
            timing['matchedOptions']=round(time.monotonic()-started,3)
            # A tap-dismissed caption or the 30 s timeout is not a confirmed
            # automatic reveal. Check this PID after the first Play opens Options.
            lines=r.adb('logcat','--pid',pid,'-d','-v','raw','-s','RotoStartup:D','*:S').splitlines()
            stages=('Loading caption attached','Loading caption revealed scene','Play branch ready')
            assert all(lines.count(stage)==1 for stage in stages) and lines.index(stages[0])<lines.index(stages[1])<lines.index(stages[2]), 'No automatic caption handoff on this launch'
            timing['captionRevealed']=True
            sys.path.insert(0,str(ROOT/'1989/mod-studio/publish'));from focused_title import read as handoff
            if label=='without-stats':
                timing['nativeFirstPlay']=handoff(r,pid,native=True)
                print('::notice title=Plain first Play opened Options::'+json.dumps(timing),flush=True)
            else:timing['statsFirstPlay']={'pid':int(pid),'output':handoff(r,pid)}
    except Exception:
        if tap_on_ready:
            # After the missed handoff only. Read the exact cold PID: the
            # previous global log filter omitted the listener event, so its
            # absence there could not localize a stop before the first challenge.
            sys.path.insert(0,str(ROOT/'1989/mod-studio/publish'));from read_game_frame import handoff_state
            handoff_state(r,pid,installer=False,boot='plain' if label=='without-stats' else 'stats')
            sys.path.insert(0,str(ROOT/'1989/spawn-build'));from title_observation import record
            record(r,pkg,'loading-'+label,False)
        raise
    finally:
        if tap is not None and tap.poll() is None:tap.kill();tap.wait()
        pid=subprocess.run(['adb','shell','pidof','screenrecord'],capture_output=True,text=True).stdout.strip()
        if re.fullmatch(r'\d+',pid):r.shell('kill','-2',pid)
        proc.wait(timeout=20);r.adb('pull',remote,local,timeout=80);r.shell('rm','-f',remote)
    raw=subprocess.check_output([get_ffmpeg_exe(),'-loglevel','error','-i',local,'-an','-vf','fps=6,scale=320:160','-f','rawvideo','-pix_fmt','gray','pipe:1']);return np.frombuffer(raw,np.uint8).reshape(-1,160,320),timing

def templates(apk):
    import UnityPy
    with zipfile.ZipFile(apk) as z:env=UnityPy.load(z.read(ASSET))
    sf,=[s for s in env.assets if s.name=='globalgamemanagers.assets'];out=[]
    for i in (1727,1728):
        im=sf.objects[i].read().image.convert('RGBA');b=np.asarray(im,np.float32);g=cv2.cvtColor(b[:,:,:3],cv2.COLOR_RGB2GRAY)*(b[:,:,3]/255);g=g.astype(np.uint8);ys,xs=np.where(g>32);assert xs.size>50;out.append(g[ys.min():ys.max()+1,xs.min():xs.max()+1])
    return out

def matching(frames,t):
    # Match the whole visible sprite, not merely OCR, an elapsed duration or a dark frame.
    best=np.zeros(len(frames));sizes=set()
    for scale in np.geomspace(15/max(t.shape),min(290/t.shape[1],136/t.shape[0]),55):
        w,h=round(t.shape[1]*scale),round(t.shape[0]*scale)
        if min(w,h)<5 or (w,h) in sizes:continue
        sizes.add((w,h));tile=cv2.resize(t,(w,h),interpolation=cv2.INTER_AREA)
        if tile.std()<8:continue
        for j,frame in enumerate(frames):
            y,x=frame.shape;area=frame[max(0,(y-h)//2-30):min(y,(y+h)//2+30),max(0,(x-w)//2-25):min(x,(x+w)//2+25)]
            if area.shape[1]>=w and area.shape[0]>=h:best[j]=max(best[j],float(cv2.matchTemplate(area,tile,cv2.TM_CCOEFF_NORMED).max()))
    return best

def unity_template(frames):
    """Find the word Unity on the stock display. Don't infer absence from a faster launch
    or an OCR miss on the modded recording: match the stock pixels in BOTH recordings."""
    import csv,io
    last=None
    for frame in frames:
        if frame.std()<4 or (last is not None and cv2.absdiff(frame,last).mean()<1):continue
        last=frame
        big=cv2.resize(frame,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC)
        img=cv2.normalize(big,None,0,255,cv2.NORM_MINMAX)
        data=cv2.imencode('.png',img)[1].tobytes()
        text=subprocess.run(['tesseract','stdin','stdout','--psm','11','tsv'],input=data,capture_output=True,check=True,timeout=10).stdout.decode()
        for word in csv.DictReader(io.StringIO(text),delimiter='\t'):
            if not re.search(r'un[i1l]ty',word['text'] or '',re.I):continue
            x,y,w,h=[int(word[k]) for k in ('left','top','width','height')]
            box=(max(0,x//4-2),max(0,y//4-2),min(frame.shape[1],(x+w+3)//4+2),min(frame.shape[0],(y+h+3)//4+2))
            l,t,r,b=box;tile=frame[t:b,l:r]
            if w>=38 and tile.std()>10:return box,tile.copy()
    raise AssertionError('Did not identify the Unity wordmark in the stock control recording')


def unity_comparison(stock,signed,*,visible=False):
    box,tile=unity_template(stock);x,y,r,b=box
    def scores(frames):return [float(cv2.matchTemplate(f[max(0,y-4):b+4,max(0,x-4):r+4],tile,cv2.TM_CCOEFF_NORMED).max()) for f in frames]
    on,off=scores(stock),scores(signed)
    result=dict(stockBox=box,stockMatches=sum(v>.85 for v in on),signedMatches=sum(v>.85 for v in off),signedPeak=round(max(off),3),signedFrames=len(off))
    result.update(sampleHz=6,stockMatchedSeconds=round(result['stockMatches']/6,2),signedMatchedSeconds=round(result['signedMatches']/6,2))
    print('::notice title=Unity wordmark on cold launch::'+json.dumps(result),flush=True)
    # Regression for the supported feature, not a claim to skip the engine.
    assert result['stockMatches']>=2 and len(signed)>0 and (result['signedMatches']>=2 if visible else result['signedMatches']==0),result
    return result

def run():
    assert r.M=='app.buffer.n1989.player.rehearsal';r.install_stock(r.APK)
    for mode in ('wifi','data'):r.shell('svc',mode,'disable')
    a=playlist(r.APK);assert a==(True,True,[('',2.0),('DVloperskylt3',2.0),('OmGiCredit_GrannyProjects',3.5)])
    # Some clean translated AVDs return to the launcher on the first start
    # of the unmodified game. Keep that recording and compare only a complete
    # stock cold launch. Neither signed handoff may take this recovery path.
    stock_label='stock'
    try:stock,stock_s=capture(r.GAME,r.LAUNCH,stock_label)
    except r.base.ReturnedHome:
        print('::notice title=Stock startup control::Unmodified game returned to Android Home. Keeping boot-stock.mp4 and recording one separate cold stock launch.',flush=True)
        stock_label='stock-after-launcher';stock,stock_s=capture(r.GAME,r.LAUNCH,stock_label)
    stock_s['recording']='boot-'+stock_label+'.mp4';stock_s['launchAttempt']=1 if stock_label=='stock' else 2
    r.shell('am','force-stop',r.GAME)
    assert 'Success' in r.adb('install',r.MANAGER);r.home()
    f=r.OUT/'Performance-Stats.roto';r.ui.push(f,f.name);r.add(f.name)
    r.ui.tap(r.tap_sign(1,'Install'));r.opened_game(r.COPY);installed=r.installed_copy(r.COPY);copy=playlist(installed);assert copy[:2]==a[:2] and len(copy[2])==1 and copy[2][0][0]=='' and abs(copy[2][0][1]-.04)<1e-6 and android_flag(r.APK) and android_flag(installed),copy;modified,signed_s=capture(r.COPY,r.STATS_ACTIVITY,'skipped',tap_on_ready=True)
    scores=[]
    for t in templates(r.APK):
        on=matching(stock,t);off=matching(modified,t);row={'stockPeak':round(float(on.max()),3),'stockMatches':int((on>.75).sum()),'signedPeak':round(float(off.max()),3)};scores.append(row)
    print('::notice title=Original versus skipped startup sprites::'+json.dumps(scores),flush=True)
    assert all(x['stockMatches']>=2 and x['signedPeak']<.70 for x in scores),scores
    from game_settings import meter,battery_display
    unity=unity_comparison(stock,modified)
    samples=meter(r.COPY,'compact-stats.png');heat=battery_display(r.COPY);play={'skipped':'matchedOptions' in signed_s}
    # Zero active mods must still produce the one-entry playlist and loading page.
    def flip(name,on):r.click(name+', By bufferclick, '+('Off' if on else 'In use'));r.click('Turn on' if on else 'Turn off')
    r.home();flip('Performance Stats',False);r.ui.tap(r.tap_sign(0,'Update'));r.opened_game(r.COPY);assert playlist(r.installed_copy(r.COPY))==copy
    alone,solo_s=capture(r.COPY,r.STATS_ACTIVITY,'without-stats',tap_on_ready=True);solo=unity_comparison(stock,alone)
    play['without-stats']='matchedOptions' in solo_s
    # The separate document test reuses these two library entries without clearing either app.
    r.home();flip('Performance Stats',True)
    from loading_caption import caption
    captions={k:caption(r.OUT/('boot-'+k+'.mp4'),r.OUT/('loading-'+k+'.png')) for k in ('skipped','without-stats')}
    result={'firstPlayAtReady':play,'renderedCaption':{k:v[0] for k,v in captions.items()},'loadingPresentation':'caption-only','captionOnlyFrames':{k:v[1] for k,v in captions.items()},'builtInWithZeroMods':True,'emulatedBatteryC':heat,'scope':'Isolated Android fixture; Unity wordmark compared with stock at 6 samples/s. Text-only loading caption dismisses on a scene sample, a tap, or timeout. Both first Plays followed automatic dismissal and a confirmed title; no claim of accelerated engine loading. Both reached title.', 'coldObservations':{'stock':stock_s,'signed':signed_s,'signedWithoutStats':solo_s},'withoutStats':solo,'stockPlaylist':a[2],'installedPlaylist':copy[2],'installedSplashFlags':copy[:2],'androidSplashEnable':True,'unity':unity,'scores':scores,'displayed':samples};result.update(edition=r.EDITION,source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']));(r.OUT/'boot-check.json').write_text(json.dumps(result,indent=2)+'\n');print('::notice title=Boot comparison::'+json.dumps(result))
if __name__=='__main__':
    try:run()
    except Exception:
        print('::error title=Boot check::'+' | '.join(traceback.format_exc(limit=7).splitlines())[-2000:],flush=True);raise
