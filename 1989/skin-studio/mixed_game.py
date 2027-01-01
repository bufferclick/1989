"""Play one mixed installation: visual + HUD + intro + wake + world + music.
No diagnostic cameras. Select files via the UI and inspect the APK installed by Android.
"""
import io, json, os, re, sys, time, traceback, zipfile
from PIL import Image, ImageStat, ImageChops
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE/'spawn-build'),str(HERE/'game-settings'),str(HERE/'world-settings')]
from check_game import BUTTON, actor, caption, r, title
from ordinary_view import record as ordinary_view
from import_test import choose, play
from recipe import ASSET, read, select
from read_wake import verify_clips
from music_readback import clips, tone, verify as verify_music
from settings_controls import game_control
from render_budget import mobile_budget

# In import order. Disable through the same visible library in reverse order.
PACKS=('Custom-Music','Classic-Wake','Low-gravity','GrannyOptimized','Legacy-Granny',
       'Fast-Intro','Granny-Spawn-Selector','Better-Controls','TEXTURES')


def package_state(apk, *, mixed, fast, budget, original_quality, stock_cameras, costume, triangles):
    with zipfile.ZipFile(apk) as z:
        parts,_=select(z.read(ASSET),re.compile(r'level1|globalgamemanagers|sharedassets0\.assets'))
    scene=read(parts['level1']);world=read(parts['globalgamemanagers'])
    assert {o.path_id for o in scene.objects.values() if o.type.name=='Camera'}==stock_cameras,'Test cameras in ordinary gameplay'
    for i,pointer in costume.items():assert scene.objects[i].read_typetree()['m_Mesh']==({'m_FileID':0,'m_PathID':0} if mixed else pointer)
    def settings(kind):
        obj,=(o for o in world.objects.values() if o.type.name==kind);return obj.read_typetree()
    gravity=settings('PhysicsManager')['m_Gravity']['y']
    assert abs(gravity-(-9.81*(.5 if mixed else 1)))<1e-4,gravity
    assert settings('QualitySettings')==(mobile_budget('QualitySettings',original_quality) if budget else original_quality)
    assert settings('PlayerSettings')['resolutionScalingMode']==int(budget)
    markers={'1989 loaded','1989 day','1989 control'}
    names={o.peek_name() for o in scene.objects.values() if o.type.name=='GameObject'}
    assert (markers & names)==(markers if fast else set())
    mesh=actor(scene).read_typetree()['m_Mesh'];assert mesh['m_FileID']==3
    if mixed:
        assert mesh['m_PathID']!=588
        obj=read(parts['sharedassets0.assets']).objects[mesh['m_PathID']]
        m=obj.read_typetree();assert obj.peek_name()=='1989 chosen visual' and any(m['m_VertexData']['m_DataSize']) and m['m_SubMeshes'][0]['indexCount']==triangles*3
    else:assert mesh['m_PathID']==588
    return mesh['m_PathID']


def run():
    p=r.COPY;assert r.M=='app.buffer.n1989.player.rehearsal' and r.shell('getprop','ro.kernel.qemu')=='1'
    # These are this fixture's own public inputs. Remove each only AFTER the app
    # acknowledges its private import. Keep Downloads small, and prove signing no
    # longer depends on the staged document (never clean a player's Downloads).
    def unstage(name):
        assert name in {k+'.roto' for k in PACKS} | {'mixed-title.wav','mixed-chase.wav','mixed-visual.glb'}
        path='/sdcard/Download/'+name;r.shell('rm','--',path)
        r.shell('am','broadcast','-a','android.intent.action.MEDIA_SCANNER_SCAN_FILE','-d','file://'+path)

    from survey import Level
    from skin_recipe import costume_parts
    with zipfile.ZipFile(r.APK) as z:
        original=Level(z,z.read(ASSET));stock_cameras={i for i,o in original.sf.objects.items() if o.type.name=='Camera'}
        costume={i:original.sf.objects[i].read_typetree()['m_Mesh'] for i,_,_ in costume_parts(original)}
    del original
    model=r.D/'mixed-visual.glb';model.write_bytes((r.D.parent/'dio.glb').read_bytes())
    r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home();r.ui.push(model,model.name)
    baseline=clips(r.APK)
    with zipfile.ZipFile(r.APK) as stock:
        part,_=select(stock.read(ASSET),re.compile('globalgamemanagers'))
        quality,=(o.read_typetree() for o in read(part['globalgamemanagers']).objects.values() if o.type.name=='QualitySettings')
    del part
    chosen={};rows=[]
    for name in PACKS:
        path=HERE/'mods'/(name+'.roto')
        with zipfile.ZipFile(path) as z:manifest=json.loads(z.read('manifest.json'))
        row=f"{manifest['title']}, By {manifest['creator']}, In use";rows.append(row)
        r.ui.push(path,path.name);r.add(path.name);r.own(r.count(len(rows)));unstage(path.name)
        if name=='Custom-Music':
            r.click(row);r.click('Edit music tracks')
            for k,rate,ch,hz,label in [('title',32000,2,690,'Title menu'),('chase',24000,1,920,'Chase')]:
                wav=r.D/f'mixed-{k}.wav';chosen[k]=(rate,ch,tone(wav,rate,ch,hz));r.ui.push(wav,wav.name)
                r.ui.tap(r.own('Choose '+k+' track',direction='down'));r.ui.file_row(wav.name)
                r.ui.wait(lambda n:n.get('package')==r.M and n.get('text')==label and n.get('checked')=='true');unstage(wav.name)
            r.click('Close')
    r.click(rows[-1]);r.click('Choose Granny visual');r.click('Choose GLB in Files');r.ui.file_row(model.name)
    r.own('Selected ',how='prefix');unstage(model.name);r.click('Return to 1989')
    def sign(n,op):
        r.ui.tap(r.tap_sign(n,op));r.opened_game(p);title(p);return r.installed_copy(p)
    def state(file,triangles=5184,**modes):return package_state(file,original_quality=quality,stock_cameras=stock_cameras,costume=costume,triangles=triangles,**modes)
    file=sign(len(PACKS),'Install');on=r.identity(file);intro=r.intro_tools()
    caption(p,'mixed',True);intro.tap(p,*BUTTON);r.own('Custom Granny visual selected');r.click('Close');r.opened_game(p);title(p)
    mesh=state(file,mixed=True,fast=True,budget=True);wake=verify_clips(r.APK,file,True);verify_music(r.APK,file,baseline,chosen,False)
    rooms=choose(intro,2,'mixed-room');played=play(intro,'mixed');normal_views={'dio':ordinary_view(r,p,intro,'dio')}
    print('::notice title=Installed mixed game::Verified the chosen mesh, wake curves, world gravity, graphics budget and both selected PCM banks in the same APK. Selected room 3 and played through to Pause.',flush=True)

    # Alter just two build choices from the installed game. The corresponding mods
    # stay enabled and keep their other slots; the changes should take effect on sign.
    r.base.start(p,r.STATS_ACTIVITY);title(p)
    def click(label):r.ui.tap(game_control(r,p,label))
    def intro_editor():
        intro.tap(p,340,490);row=game_control(r,p,'Fast Intro mod  ·  3.2');r.ui.tap(row);click('Settings');click('Intro speed')
    def exit_editor():click('Back');click('Back');click('Close');title(p)
    from read_intro import inspect_scene
    # Read the actual title row, not just its image filename. The old launcher
    # art and the current in-game family thumbnail are deliberately different.
    intro.tap(p,340,490);node=game_control(r,p,'Fast Intro mod  ·  3.2');l,t,rr,b=map(int,re.findall(r'-?\d+',node.get('bounds')))
    raw=r.base.snap(p);assert raw;expected=Image.open(HERE/'mod-studio/app/src/main/res/drawable-nodpi/mod_fast_intro.png').convert('RGB').resize((48,48));old=Image.open(HERE.parent/'1989roto/mods-src/fast-intro/overlay/app/icon.png').convert('RGB').resize((48,48))
    with Image.open(io.BytesIO(raw)) as img:
        # 38dp image after 5dp row padding, fixed 288dpi observation device.
        sz=round(38*1.8);x=l+round(5*1.8);y=(t+b-sz)//2;actual=img.convert('RGB').crop((x,y,x+sz,y+sz)).resize((48,48));actual.save(r.OUT/'fast-intro-game-icon.png')
    def error(ref):return round(sum(ImageStat.Stat(ImageChops.difference(actual,ref).crop((5,5,43,43))).mean)/3,2)
    icon=[error(expected),error(old)];assert icon[0]<20 and icon[0]+8<icon[1],('Wrong in-game icon',icon,node.get('bounds'));click('Close');title(p)
    intro_editor();click('Intro multiplier');r.shell('input','keycombination','113','29');r.shell('input','text','7.5');r.shell('input','keyevent','KEYCODE_ENTER');click('Save speed');game_control(r,p,'Intro: 7.5×');game_control(r,p,'new sign is required, to make the change');exit_editor()
    intro.tap(p,340,490);click('GrannyOptimized  ·  1.0');click('Settings');click('Graphics budget');click('Graphics: lower detail');game_control(r,p,'Graphics: original detail');exit_editor()
    installed=r.shell('pm','path',p).removeprefix('package:');assert installed.startswith('/data/app/') and r.shell('sha256sum',installed).split()[0]==on['sha256']
    r.home();file=sign(len(PACKS),'Update');assert state(file,mixed=True,fast=True,budget=False)==mesh
    phases=inspect_scene(file,True,speed=7.5,mixed=True);pid=r.shell('pidof',p);assert re.fullmatch(r'\d+',pid)
    intro.tap(p,*intro.start_to_tips(p,'custom-speed'));intro.frame(p,'custom-speed-hud',intro.HUD,intro.STICK)
    end=time.monotonic()+25
    while time.monotonic()<end:
        events=intro.signals(pid);stamps={k:min((t for t,s in events if s==k),default=None) for k in ('loaded','day','control')}
        if all(t is not None for t in stamps.values()):break
        time.sleep(.4)
    assert all(t is not None for t in stamps.values()) and stamps['loaded']<=stamps['day']<stamps['control'],('No observed phase handoff at the edited speed',stamps)
    intro.tap(p,63,60);intro.frame(p,'custom-speed-responsive',intro.PAUSE,intro.OPTIONS);assert r.shell('pidof',p)==pid
    # Persist through play, leaving the game and a process death. Reopening
    # the editor must show the signed non-default value without an APK change.
    from local_game import leave_for_cold
    leave_for_cold(r,p);r.base.start(p,r.STATS_ACTIVITY);title(p);intro_editor();click('Intro: 7.5×');game_control(r,p,'Intro: normal');click('sign in 1989');r.own(r.count(len(PACKS)))
    file=sign(len(PACKS),'Update');assert state(file,mixed=True,fast=False,budget=False)==mesh;inspect_scene(file,False,mixed=True)
    verify_clips(r.APK,file,True);verify_music(r.APK,file,baseline,chosen,False)
    print('::notice title=Independent next-sign choices::Same installed APK while editing. Next sign restored normal intro and stock graphics without dropping the GLB, wake, gravity or custom music.',flush=True)

    # A different real file, on the SAME ordinary signed copy. No synthetic
    # pose or diagnostic camera replaces the player view in these samples.
    model.write_bytes((r.D.parent/'hierophant.glb').read_bytes());r.ui.push(model,model.name)
    intro.tap(p,*BUTTON);r.own('Choose GLB in Files');r.click('Choose GLB in Files');r.ui.file_row(model.name)
    r.own('Selected ',how='prefix');unstage(model.name);r.click('Return to 1989');r.own(r.count(len(PACKS)))
    file=sign(len(PACKS),'Update');state(file,triangles=2569,mixed=True,fast=False,budget=False)
    choose(intro,2,'hierophant-room',previous=rooms);play(intro,'hierophant-play');normal_views['hierophant']=ordinary_view(r,p,intro,'hierophant')
    r.home()
    for row in reversed(rows):r.click(row);r.click('Turn off')
    off=sign(0,'Update');caption(p,'mixed-off',False);state(off,mixed=False,fast=False,budget=False)
    verify_clips(r.APK,off,False);verify_music(r.APK,off,baseline,{},False)
    with zipfile.ZipFile(off) as z,zipfile.ZipFile(r.APK) as stock:
        pattern=re.compile(r'level1|sharedassets0\.assets');assert select(z.read(ASSET),pattern)[0]==select(stock.read(ASSET),pattern)[0]
    assert r.identity(off)['signerSha256']==on['signerSha256']
    result=dict(source=os.environ['GITHUB_SHA'],edition=r.EDITION,run=int(os.environ['GITHUB_RUN_ID']),enabled=PACKS,game=on['sha256'],
                selectedMesh=mesh,roomStop=3,rooms=rooms,ordinaryViews=normal_views,customSpeed=7.5,installedClock=phases,observedPhaseTimes=stamps,gameIconErrors=icon,leftOfShop=True,restoredActorAndRun=True,sameSigner=True,
                wakeClips=len(wake),selectedTracks=list(chosen),nextSignModesRestored=True,**played)
    (r.OUT/'mixed.json').write_text(json.dumps(result,indent=2)+'\n');print('::notice title=Mixed visual and controls game::'+json.dumps(result),flush=True)


if __name__=='__main__':
    try:run()
    except Exception:print('::error title=Mixed profile check::'+' | '.join(traceback.format_exc(limit=7).splitlines())[-2000:],flush=True);raise
