"""Observe the Unity result, not just the editor: same APK, independent old/new
hit regions, gear size and opacity on the gameplay image, then a new process."""
import io,json,math,os,re,sys,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image

def gear(raw,empty,point,nominal):
    def gray(b):return np.asarray(Image.open(io.BytesIO(b)).convert('L'))
    ref=Image.open(Path(os.environ['RUNNER_TEMP'])/'control-references/Settings.png').convert('RGBA');p=np.asarray(ref).astype(float)/255
    ink=(255*p[:,:,3]*p[:,:,:3].mean(2)).astype(np.uint8);x,y=point;im=gray(raw);best=None
    for sz in range(round(nominal*.82),round(nominal*1.18)+1,2):
        tile=cv2.resize(ink,(sz,sz));l,t=max(0,x-sz//2-10),max(0,y-sz//2-10);area=im[t:min(im.shape[0],y+sz//2+12),l:min(im.shape[1],x+sz//2+12)];
        if min(area.shape)<sz:continue
        _,score,_,(dx,dy)=cv2.minMaxLoc(cv2.matchTemplate(area,tile,cv2.TM_CCOEFF_NORMED));candidate=(score,sz,l+dx,t+dy)
        if best is None or score>best[0]:best=candidate
    score,sz,l,t=best;assert score>.62,(point,best);cx=l+sz//2;cy=t+sz//2;assert math.dist(point,(cx,cy))<10,(point,best)
    result={'size':sz,'center':[cx,cy],'match':round(score,3)}
    if empty:
        base=gray(empty)[t:t+sz,l:l+sz].astype(float);actual=im[t:t+sz,l:l+sz].astype(float);model=cv2.resize(ink,(sz,sz)).astype(float);mask=(model>235)&(base<165);assert mask.sum()>30
        result['alpha']=round(float(np.median((actual[mask]-base[mask])/(model[mask]-base[mask]))),3)
    return result

def check(r,pkg,intro,on,initial):
    root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/d) for d in ("game-settings","optimization-lab","local-game")]
    from local_game import _stick,title
    from day_one import start_from_options
    from preset_faces import check as faces
    from check_settings_file import export,select
    def node(text):return r.ui.wait(lambda n:n.get('package')==pkg and text in (n.get('text'),n.get('content-desc')),timeout=25)
    def tap(text):r.ui.tap(node(text))
    def bounds(n):return tuple(map(int,re.findall(r'-?\d+',n.get('bounds'))))
    def center(n):x,y,u,v=bounds(n);return ((x+u)//2,(y+v)//2)
    original=_stick(initial);base=gear(initial,None,(63,60),85)
    def pause(x,y,label):intro.tap(pkg,x,y);intro.frame(pkg,label,intro.PAUSE,intro.OPTIONS)
    def editor():
        intro.tap(pkg,719,383);node('Save');node('Reset controls')
        assert bounds(node('HUD play area'))==(0,0,1440,720),'Chrome has reduced the gameplay viewport'
        assert not any(n.get('package')==pkg and (n.get('class')=='android.widget.SeekBar' or n.get('text')=='Test in game') for n in r.ui.tree())

    def resume(label):intro.tap(pkg,945,493);return intro.frame(pkg,label,intro.HUD,((136,96,194,228),))
    pause(63,60,'live-pause');editor()
    # Compare the two actual surfaces in their own common pixel coordinate
    # system, not image DP or self-reported view dimensions. These three faces
    # are present continuously; the other three are contextual game actions.
    bounds_seen={name:bounds(node(name+' control')) for name in ('Move','Pause','Crouch','Interact','Drop','Use')}
    board=r.base.snap(pkg);assert board
    def bright(raw,box):
        l,t,u,b=box;dw,dh=(u-l)//7,(b-t)//7;l=max(l-dw,0);t=max(t-dh,0)
        a=np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'))[t:b+dh,l:u+dw];white=np.uint8((a.min(axis=2)>218)&(np.ptp(a,axis=2)<24))
        n,labels,stats,_=cv2.connectedComponentsWithStats(white);keep=[i for i in range(1,n) if stats[i,4]>=30]
        y,x=np.nonzero(np.isin(labels,keep));assert len(x)>130,('No gameplay face',box)
        return [int(x.min()+l),int(y.min()+t),int(x.max()+l+1),int(y.max()+t+1)]
    sizes={}
    for name in ('Move','Pause','Crouch'):
        rect=bounds_seen[name];preview=bright(board,rect);playing=bright(initial,rect);sizes[name]=[preview,playing]
        assert max(abs(a-b) for a,b in zip(preview,playing))<=5,('Preview not at gameplay size',name,preview,playing)
    try:inks=faces(r,package=pkg)
    except AssertionError as err:
        # Do not certify bad or missing faces. Preserve the independent save,
        # geometry and raycast observations even when the art comparison fails.
        inks={};print('::error title=Editor faces::'+str(err)[:900],flush=True)
    def drag(name,xy):
        area=bounds(node('HUD play area'));l,t,u,v=area;src=center(node(name+' control'));dest=tuple(round(x) for x in (l+(u-l)*xy[0],t+(v-t)*xy[1]));r.shell('input','swipe',*map(str,(*src,*dest,450)));after=center(node(name+' control'));assert math.dist(dest,after)<=4,(name,src,dest,after)
        return [round(1440*(after[0]-l)/(u-l)),round(720*(after[1]-t)/(v-t))]
    def slider(name,fraction):
        desc=name+':'
        which=lambda n:n.get('package')==pkg and n.get('content-desc','').startswith(desc)
        n=r.ui.wait(which);x,y,u,v=bounds(n)
        # Android Rects are right-exclusive: (right, centreY) is outside the
        # SeekBar. Stay inside even when requesting its maximum; read back what
        # the actual control accepted, never assign a value by instrumentation.
        at=max(x,min(u-min(6,max(1,(u-x)//32)),round(x+(u-x)*fraction)));r.shell('input','tap',str(at),str((y+v)//2))
        result=int(re.search(r'\d+',r.ui.wait(which).get('content-desc'))[0])
        if fraction==1.:assert result==100,(name,(x,u),at,result)
        return result
    def exact(name,wanted):
        # Read the real thumb control at each step. Android slider padding (and
        # therefore the x of 100%) varies with the floating panel's width.
        which=lambda n:n.get('package')==pkg and n.get('content-desc','').startswith(name+':')
        x,y,u,v=bounds(r.ui.wait(which));lo=x+1;hi=u-2
        while lo<=hi:
            at=(lo+hi)//2;r.shell('input','tap',str(at),str((y+v)//2));got=int(re.search(r'\d+',r.ui.wait(which).get('content-desc'))[0])
            if got==wanted:return
            if got<wanted:lo=at+1
            else:hi=at-1
        raise AssertionError(('Cannot select exact value on slider',name,wanted,got,(x,y,u,v)))
    # Exercise Crouch, Discard, and check that the draft did not move it.
    # Keep that stock silhouette independent of the controls whose new gameplay
    # locations are under test. The other five drags stay in the saved draft.
    crouch=center(node('Crouch control'));moves={'Crouch':drag('Crouch',(.21,.35))}
    tap('Discard');intro.frame(pkg,'discarded-in-pause',intro.PAUSE,intro.OPTIONS);editor();assert center(node('Crouch control'))==crouch
    for name,xy in [('Interact',(.82,.29)),('Drop',(.55,.82)),('Use',(.84,.74)),('Move',(.30,.65)),('Pause',(.74,.61))]:
        moves[name]=drag(name,xy)
    stick=moves['Move'];target=moves['Pause'];tap('Pause control');s=slider('Scale',.69);a=slider('Opacity',.63);assert 145<=s<=170 and 50<=a<=80,(s,a)
    def centers():
        ns=r.ui.tree();return {k:center(next(n for n in ns if n.get('package')==pkg and n.get('content-desc')==k+' control')) for k in moves}
    before=centers();tap('Apply to all');after=centers()
    # Appearance scales around the Unity family origin. USE's text is a
    # deliberately off-centre child of RemoteUse (unlike the Paused gear).
    # Compare the family anchors, not the centre of the enlarged child text.
    geometry=json.loads((root/'android/app/build/generated/player-world/play-geometry.json').read_bytes())['faces']
    keys=['Move','Pause','Crouch','Interact','Drop','Use'];by_name=dict(zip(keys,geometry,strict=True))
    def offset(name,size):return [v*720*size/108000 for v in by_name[name][6:8]]
    for name in before:
        prior=s if name=='Pause' else 100
        assert max(abs(old-a0-new+a1) for old,new,a0,a1 in zip(before[name],after[name],offset(name,prior),offset(name,s)))<=2,(name,before,after)
    tap('Done')
    # Read these two from the editor BEFORE restoring their independent bright
    # gameplay witnesses. Read the other four from the actual saved game export.
    applied={}
    for n in ('Move','Crouch'):
        tap(n+' control')
        node(f'Scale: {s}%');node(f'Opacity: {a}%')
        applied[n]=[s,a]
        exact('Scale',100);exact('Opacity',100);tap('Done')
    stick_errors={}
    def read_stick(label,wanted,tolerance):
        # A mobile canvas may re-enable independently of the Pause button
        # canvas. Require two matching observations, not a fixed sleep or one
        # intermediate frame. Keep separate hit/Save/cold observations on a miss.
        end=time.monotonic()+9;prior=None;last=None
        while time.monotonic()<end:
            raw=r.base.snap(pkg);assert raw
            try:last=_stick(raw)
            except ValueError:last=None
            if last is not None and math.dist(wanted,last)<=tolerance:
                if prior is not None and math.dist(last,prior)<=4:break
                prior=last
            else:prior=None
            time.sleep(.4)
        else:stick_errors[label]={'expected':wanted,'last':last}
        (r.OUT/(label+'.png')).write_bytes(raw);return last,raw
    r.screen('live-drag-and-appearance.png');oldpid=r.shell('pidof',pkg);assert re.fullmatch(r'\d+',oldpid);tap('Save');intro.frame(pkg,'saved-back-in-pause',intro.PAUSE,intro.OPTIONS);resume('saved-running')
    moved,raw=read_stick('live-after-save',stick,8);first=gear(raw,initial,target,base['size']*s/100);assert abs(first['alpha']-a/100)<.19,(a,first)
    intro.tap(pkg,63,60);intro.frame(pkg,'old-gear-ignored',intro.HUD,((136,96,194,228),))
    hit=(target[0]+base['size']//2+5,target[1]);pause(*hit,'new-enlarged-hit')
    print('::notice title=Tested live layout::'+json.dumps(dict(stick=moved,requested=stick,defaultStick=original,gear=first,oldIgnored=True,enlargedHit=hit)),flush=True)
    assert r.shell('pidof',pkg)==oldpid,'Save left the original game process'
    from local_game import leave_for_cold
    leave_for_cold(r,pkg);r.base.start(pkg,r.STATS_ACTIVITY);title(pkg);pid=r.shell('pidof',pkg);assert int(pid)!=int(oldpid);intro.tap(pkg,340,390);start_from_options(r,pkg,intro,'cold-live',granny=False,hud_boxes=((136,96,194,228),))
    cold,raw=read_stick('live-after-cold',stick,8);second=gear(raw,initial,target,base['size']*s/100);assert abs(second['alpha']-a/100)<.19 and abs(first['size']-second['size'])<6;pause(*hit,'cold-enlarged-hit');(r.OUT/'cold-layout.png').write_bytes(raw)
    installed=r.identity(r.installed_copy(pkg));assert installed==on
    r.home();r.own('Play installed game');doc=export(custom=True);saved=doc['betterControls'];assert saved['Settings'][2:]==[s,a,True] and list(saved['Joystick'][2:])==[100,100,True]
    for name,k in [('Move','Joystick'),('Pause','Settings'),('Interact','Main'),('Drop','Drop'),('Use','Use')]:
        x,y,_,_,edited=saved[k];assert edited and math.dist([1440*x+offset(name,100)[0],720*y+offset(name,100)[1]],moves[name])<5,(name,saved[k],moves[name])
    assert saved['Crouch'][2:]==[100,100,False],saved['Crouch']
    for n,k in [('Pause','Settings'),('Interact','Main'),('Drop','Drop'),('Use','Use')]:
        applied[n]=saved[k][2:4]
    assert applied==dict.fromkeys(moves,[s,a]),applied
    assert math.dist([1440*saved['Settings'][0],720*saved['Settings'][1]],target)<5
    # Explicit export/import must carry the live rows, and reject invalid replacement.
    bad=json.loads(json.dumps(doc));bad['betterControls']['Settings'][3]=101;select(bad,'invalid-layout.settings');r.own('Not a compatible global.settings',how='prefix');imported=json.loads(json.dumps(doc));imported['betterControls']['Joystick'][:2]=[.42,.60]
    select(imported,'saved-layout.settings');r.own('Imported global.settings.',how='prefix')
    r.base.start(pkg,r.STATS_ACTIVITY);title(pkg);intro.tap(pkg,340,390);start_from_options(r,pkg,intro,'import-live',granny=False,hud_boxes=((136,96,194,228),))
    imported_stick,_=read_stick('live-after-import',[.42*1440,.60*720],8)
    r.home();r.own('Play installed game');restored=export(custom=True,name='import-readback.settings');assert restored['betterControls']==imported['betterControls']
    # Cancel must leave the imported save intact. Confirm changes all six rows,
    # the visible stick, and the gear's real hit target without another sign.
    r.base.start(pkg,r.STATS_ACTIVITY);title(pkg);intro.tap(pkg,340,390);start_from_options(r,pkg,intro,'reset-live',granny=False,hud_boxes=((136,96,194,228),))
    pause(*hit,'reset-pause');editor();where=center(node('Move control'));tap('Reset controls');node('Reset controls? Are you sure?');tap('Cancel');assert center(node('Move control'))==where
    tap('Reset controls');tap("Yes, I'm sure");intro.frame(pkg,'reset-back-in-pause',intro.PAUSE,intro.OPTIONS);resume('reset-running');reset,raw=read_stick('reset-in-game',original,8);gear(raw,None,(63,60),base['size']);pause(63,60,'stock-hit-after-reset')
    r.home();r.own('Play installed game');defaults=export(custom=True,name='reset-layout.settings')['betterControls'];assert len(defaults)==6 and all(v[2:]==[100,100,False] for v in defaults.values())
    print('::notice title=Saved layout readbacks::'+json.dumps(dict(savedRows=len(saved),pids=[oldpid,pid],unchangedApk=installed==on,stockStick=original,savedStick=moved,coldStick=cold,importedStick=imported_stick,savedGear=first,coldGear=second,stickErrors=stick_errors)),flush=True)
    assert not stick_errors and math.dist(moved,original)>150 and math.dist(cold,moved)<=6 and math.dist(imported_stick,cold)>120,(stick_errors,original,moved,cold,imported_stick)
    return dict(fullViewport=[1440,720],measuredFaces=sizes,resetStick=reset,resetCancelledThenConfirmed=True,slidersOnSelection=True,liveRuntime=True,editorDrags=moves,importedStick=imported_stick,presetFaces=inks,stockGear=base,savedGear=first,coldGear=second,stockStick=original,savedStick=moved,coldStick=cold,scale=s,opacity=a,oldLocationIgnored=True,enlargedHit=list(hit),coldHit=True,applyAllKeptCenters=True,appliedAppearance=applied,portableLayoutRestored=True,apk=on['sha256'],coldApk=installed['sha256'],pids=[int(oldpid),int(pid)])
