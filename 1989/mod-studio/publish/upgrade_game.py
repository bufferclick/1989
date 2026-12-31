"""Measure the installed game before/after replacing the *same* stable player.
Use only the stock APK, manager UI, Android installer, game UI and test screenshots.
The fixture transport is never used here. Run only on an initially empty release AVD.
"""
from pathlib import Path
import struct, hashlib, io, json, os, re, sys, time, subprocess, zipfile
from PIL import Image,ImageChops,ImageFilter
from retained_library import PKG, ROOT, TMP, RESULTS, ui, verified, launch, prior_pack
from upgrade_pair import POPULATED_FROM,pair,edition_code,library_label,credits_input,mod_update_badge

OLD, NEW=pair()
VIEW='app.buffer.n1989.studio.ModStudio'
def stats(edition):return library_label(edition,'Performance Stats','bufferclick','In use')
def fast(edition,state):return library_label(edition,'Fast Intro mod','bufferclick',state)
FAMILY='16978da8-36a3-4a52-a854-3304743086b3'

def proof(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def font_ink(frame,older):
    # Compare the letters "FPS" locally, not two room backgrounds or the width of
    # a changing number. Use the interior of the meter without the panel edges.
    im=Image.open(frame).convert('L');assert im.size==(1440,720)
    clip=im.crop((22,668 if older else 680,137,703));ink=ImageChops.subtract(clip,clip.filter(ImageFilter.MinFilter(5)))
    threshold=80 if older else 48
    # Positive high-frequency glyphs in each row & high local foreground/background contrast.
    rows=[y for y in range(ink.height) if sum(ink.getpixel((x,y))>=threshold for x in range(ink.width))>=3]
    groups=[]
    for y in rows:
        if groups and groups[-1][-1]+1==y:groups[-1].append(y)
        else:groups.append([y])
    ys=max(groups,key=len);points=sorted(ink.getpixel((x,y)) for x in range(ink.width) for y in ys)
    return {'glyphRows':len(ys),'contrastP98':points[round(.98*(len(points)-1))]}

def old_meter(r,path):
    seen=[];end=time.monotonic()+45
    while time.monotonic()<end and len(set(seen))<2:
        b=r.base.snap(r.COPY);assert b is not None
        im=Image.open(io.BytesIO(b)).convert('L');assert im.size==(1440,720)
        tile=im.crop((8,674,265,703)).resize((771,87)).point(lambda v:0 if v>188 else 255)
        buf=io.BytesIO();tile.save(buf,'PNG')
        text=subprocess.run(['tesseract','stdin','stdout','--psm','7'],input=buf.getvalue(),capture_output=True,check=True,timeout=9).stdout.decode(errors='replace')
        m=re.search(r'(?<![\d.])(\d+)\s*FPS\s*[^0-9]*?(\d+\.\d)\s*ms\b',text,re.I)
        if m:
            fps,ms=map(float,m.groups())
            if fps>0 and ms>0 and abs(fps*ms-1000)<ms*.51+fps*.051+1:
                path.write_bytes(b);seen.append((fps,ms))
    assert len(set(seen))>=2,'No changing visible readings in the original 26.13 game'
    return seen

def device():
    assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted' and ui.shell('getprop','ro.kernel.qemu').strip()==b'1'
    d=TMP/'studio';d.mkdir();(d/'out').mkdir();(d/'manager-package').write_text(PKG+'\n')
    sys.path.insert(0,str(ROOT/'1989/mod-studio/ci'))
    import device_studio as r
    assert r.EDITION==NEW and r.M==PKG and not ui.shell('pm','list','packages',PKG).strip()
    r.install_stock(r.APK);return r

def import_old(r):
    # Old player cannot see a newer feed while building the original game.
    for mode in ('wifi','data'):ui.shell('svc',mode,'disable')
    r.base.start(PKG,VIEW);r.own(OLD)
    for name in ('Fast-Intro','Performance-Stats'):
        f=prior_pack(OLD,name);ui.push(f,f.name);r.add(f.name)
    r.click(fast(OLD,'In use'));r.click('Turn off');r.own(r.count(1))
    with zipfile.ZipFile(prior_pack(OLD,'Performance-Stats')) as z:version=json.loads(z.read('manifest.json'))['version']
    check_details(r,stats(OLD),version)
    return version

def check_details(r,row,version):
    r.click(row);r.click('Mod details');ui.wait(lambda n:n.get('package')==PKG and 'Mod ID: buffer.performance-stats · v'+version+'\n' in ui.label(n) and 'Bundle ID: '+FAMILY in ui.label(n));r.click('OK')

def installed(r, player, label, entry_images=None):
    # Inspect what Android has actually installed. Compare its one additional
    # dex to the host bundled in *that* player, not to an expected filename.
    f=r.installed_copy(r.COPY);ident=r.identity(f)
    assert ident['package']==r.COPY and ident['launcher']==r.STATS_ACTIVITY and len(ident['signerSha256'])==1
    with zipfile.ZipFile(r.APK) as stock, zipfile.ZipFile(f) as game, zipfile.ZipFile(player) as manager:
        dex=lambda z:{p for p in z.namelist() if re.fullmatch(r'classes[0-9]*[.]dex',p)}
        member,=dex(game)-dex(stock);host=manager.read('assets/frame-meter.bin')
        assert game.read(member)==host and b'meter=true' in game.read('assets/1989-game.properties').splitlines()
    from check_boot import playlist
    splash,engine,entries=playlist(f)
    remaining=2. if edition_code(NEW)<26017 else struct.unpack('<f',struct.pack('<f',.04))[0]
    expected=[('',remaining)] if label=='after' or edition_code(OLD)>=26020 else [('',2.),('DVloperskylt3',2.),('OmGiCredit_GrannyProjects',3.5)]
    assert splash and engine and entries==expected,('Installed credit playlist',label,entries)
    result={k:ident[k] for k in ('package','sha256','signerSha256','launcher')}
    result.update(hostSha256=hashlib.sha256(host).hexdigest(),playlist=entries)
    if entry_images is not None:
        from title_entry_check import installed_alpha
        result['initialFadeAlpha']=installed_alpha(f,label,entry_images)
    print('::notice title=Installed game host::'+json.dumps({'stage':label,**result}),flush=True)
    return result

def sign(r,count,action,label,player,entry_images=None):
    ui.tap(r.tap_sign(count,action));r.opened_game(r.COPY)
    # For the 26.21 → 26.22 game Update, foreground is not proof of a ready
    # renderer. Killing a still-starting GLES request here exercises abandoned-
    # launch recovery (Auto), not normal in-place retention. Observe a real Play
    # tap and the saved choice in THIS process before deliberately cold-starting.
    first=r.shell('pidof',r.COPY) if edition_code(NEW)>=26022 and action=='Update' else None
    result=installed(r,player,label,entry_images)
    if first is not None:
        from repair_upgrade import installer_renderer
        try:
            from focused_title import read
            result['installerHandoff']=installer_renderer(r,first)
            result['installerHandoff']['output']=read(r,first)
        except (RuntimeError,AssertionError):
            from read_game_frame import handoff_state
            handoff_state(r,first)
            raise
    if first is not None:
        from local_game import leave_for_cold
        leave_for_cold(r,r.COPY)
    r.base.start(r.COPY,r.STATS_ACTIVITY)
    try:
        try:r.base.get_frame(r.COPY,label+'-title.png',r.base.REFS/'before-play.png',r.base.TITLE,detect_home=True)
        except r.base.ReturnedHome:
            if first is not None:raise  # the populated update must survive this very next launch
            # Historical control: retry only a Unity cold-start launcher exit.
            r.base.start(r.COPY,r.STATS_ACTIVITY);r.base.get_frame(r.COPY,label+'-title.png',r.base.REFS/'before-play.png',r.base.TITLE)
        if first is not None:
            cold=r.shell('pidof',r.COPY);assert re.fullmatch(r'\d+',cold) and cold!=first, 'Cold check did not open a new game process'
            # A native-surface title can already match while Stats is moving the
            # display to its texture. Measure the completed handoff in this exact
            # process, without relaunching, tapping, or accepting the early frame.
            deadline=time.monotonic()+12
            while True:
                try:output=read(r,cold);break
                except AssertionError:
                    if time.monotonic()>=deadline or r.shell('pidof',r.COPY)!=cold:raise
                    time.sleep(.18)
            result['installerHandoff'].update(coldPid=int(cold),coldOutput=output)
    except RuntimeError:
        # A dim or frozen title is still a failure. Don't normalize it to
        # pass the matcher, dismiss the installer or reset any data.
        from read_game_frame import stopped_title
        stopped_title(r,label)
        try:pid=r.shell('pidof',r.COPY)
        except subprocess.CalledProcessError:pid=''
        if re.fullmatch(r'[0-9]+',pid):
            power=r.shell('dumpsys','power');diag=r.adb('logcat','-d','--pid',pid,'RotoFrameStats:I','*:S')
            print('::notice title=Game display state::'+json.dumps({'stage':label,'pid':pid,'foreground':r.base.foreground()==r.COPY,'awake':'mWakefulness=Awake' in power,'displayOn':'Display Power: state=ON' in power,'hwui':'HWUI=true' in diag,'routed':'routed=true' in diag,'receivedBuffer':'positive timestamp=true' in diag}),flush=True)
        raise
    return result

def run(public, build_check=False):
    assert not build_check or (not public and POPULATED_FROM.get(NEW)==OLD and edition_code(NEW)>=26022)
    r=device();previous=TMP/'previous-stable/1989.apk';before=verified(previous,OLD);obs={}
    new_player=TMP/('public-installed.apk' if public else 'reviewed-player.apk')
    from game_settings import meter
    entry_images=None
    if edition_code(NEW)>=26022:
        from title_entry_check import expected_images
        entry_images=expected_images(r.APK, previous_clear=edition_code(OLD)>=26022)
        # Device-local, process-scoped diagnostics on the disposable upgrade AVD only.
        for tag in ('RotoBench','RotoStartup'):r.shell('setprop','log.tag.'+tag,'DEBUG')
    compact=edition_code(OLD)>=26014
    def original_game():
        obs['statsFrom']=import_old(r);obs['before']=sign(r,1,'Install','before',TMP/'previous-stable/1989.apk',entry_images)
        obs['oldSamples']=meter(r.COPY,'old-meter.png') if compact else old_meter(r,r.OUT/'old-meter.png')
        if POPULATED_FROM.get(NEW)==OLD:
            from repair_upgrade import seed
            from local_game import enter_hud
            enter_hud(r.COPY,r.intro_tools(),'initialized-before-update')
            r.shell('input','keyevent','KEYCODE_HOME');time.sleep(1.5)
            populated=seed(r,OLD)
            obs['repair']=dict(beforeBalance=populated['decimals']['goldCoins'],beforeOwned=bool(populated['integers']['grandpaOptionPurchased']),oldSavedRenderer='Vulkan' if OLD=='26.20' else 'OpenGL ES 3',publicExportWithoutUnity=True)
        r.shell('input','keyevent','KEYCODE_HOME');r.shell('am','force-stop',PKG)
    if public:
        import public_update
        def seed():
            original_game()
            for mode in ('wifi','data'):ui.shell('svc',mode,'enable')
        public_update.check(seed)
    else:
        assert b'Success' in ui.adb('install',TMP/'previous-stable/1989.apk');original_game()
        # The build can run this same game trial BEFORE selection. Use the actual
        # signed APK and check both identities; never invent a release record.
        # The post-selection and public paths still demand their existing receipts.
        if build_check:
            from repair_upgrade import check_players
            candidate=r.identity(new_player);check_players(r.identity(previous),candidate,before,NEW)
        else:candidate=verified(new_player,NEW)
        assert candidate['signerSha256']==before['signerSha256']
        assert b'Success' in ui.adb('install','-r',TMP/'reviewed-player.apk');launch(NEW,edition_code(NEW))
    def unchanged_game(stage):
        # Hash the package Android is actually launching, not the manager's staged file.
        path=r.shell('pm','path',r.COPY).removeprefix('package:')
        assert re.fullmatch(r'/data/app/[^\s]+/base[.]apk',path)
        h=r.adb('shell','sha256sum',path,timeout=90).split()[0]
        assert h==obs['before']['sha256'],stage+' unexpectedly rebuilt the installed game'
        obs[stage]=h
    r.own(NEW);r.own('2 mods loaded');unchanged_game('gameAfterPlayerUpdate')
    with zipfile.ZipFile(ROOT/'1989/mods/Performance-Stats.roto') as z:target=json.loads(z.read('manifest.json'))['version']
    offered=public and obs['statsFrom']!=target
    row=stats(NEW)
    if offered:
        r.own('1 mod can be updated',timeout=90,direction='down');row+=', '+mod_update_badge(NEW)
    check_details(r,row,obs['statsFrom']);ui.control(fast(NEW,'Off'))
    if offered:
        r.screen('public-mod-offer.png');ui.tap(ui.control('1 mod can be updated',down=False))
        if edition_code(NEW)>=26023:r.own('Update this mod?');r.pos('Update')
        r.own('1 mod updated' if edition_code(NEW)>=26018 else '1 updated in place. Sign and install the game again to use updated mods.');check_details(r,stats(NEW),target);ui.control(fast(NEW,'Off'))
        unchanged_game('gameAfterPackUpdate')
    # Include the actual released/candidate credits pack; it does not control the meter.
    if edition_code(NEW)<=26019:  # Replaying an already issued player uses its historical pack.
        credits=(TMP/'published-packs/No-Start-Credits.roto' if public else ROOT/'1989/mod-studio/ci/fixtures/public-26.19/No-Start-Credits.roto')
        candidate_sha=None if public else json.loads((RESULTS/f'v{NEW}/record.json').read_bytes())['sha256'][credits.name]
        obs['creditsInput']=credits_input(credits,issued=public,candidate_sha=candidate_sha)
        ui.push(credits,credits.name);r.add(credits.name);r.own(r.count(2));obs['after']=sign(r,2,'Update','after',TMP/('public-installed.apk' if public else 'reviewed-player.apk'))
    else:
        obs['creditsInput']='built-in';obs['after']=sign(r,1,'Update','after',new_player,entry_images)
    assert obs['after']['signerSha256']==obs['before']['signerSha256'] and obs['after']['sha256']!=obs['before']['sha256']
    if edition_code(OLD)<26015:
        assert obs['after']['hostSha256']!=obs['before']['hostSha256'],'The renderer was not replaced'
    if 'repair' in obs:
        from repair_upgrade import restored
        assert obs['after']['hostSha256']!=obs['before']['hostSha256']
        restored(r,obs['repair'],cold_pid=obs['after'].get('installerHandoff',{}).get('coldPid'))
    obs['newSamples']=meter(r.COPY,'new-meter.png')
    if compact:
        width=lambda samples:len(str(int(samples[-1][0])))
        for _ in range(3):
            if width(obs['oldSamples'])==width(obs['newSamples']):break
            obs['newSamples']=meter(r.COPY,'new-meter.png')
    obs['fonts']={k:font_ink(r.OUT/(k+'-meter.png'),k=='old' and not compact) for k in ('old','new')};a,b=obs['fonts'].values()
    if (OLD,NEW)==('26.14','26.15'):
        from meter_position import displacement
        obs['position']=displacement(r.OUT/'old-meter.png',r.OUT/'new-meter.png',obs['oldSamples'][-1][0],obs['newSamples'][-1][0])
        assert (obs['position']['dxPixels'],obs['position']['dyPixels'])==(2,0) and abs(b['glyphRows']-a['glyphRows'])<=1,('Meter must move right without resizing',obs['position'],a,b)
    elif (OLD,NEW)==('26.13','26.14'):
        assert b['glyphRows']<a['glyphRows'] and b['contrastP98']<a['contrastP98']*.8,('Meter must be visibly smaller and fainter',a,b)
    elif edition_code(OLD)>=26015:
        from meter_position import displacement
        obs['position']=displacement(r.OUT/'old-meter.png',r.OUT/'new-meter.png',obs['oldSamples'][-1][0],obs['newSamples'][-1][0])
        expected_dy=-2 if edition_code(OLD)<26017<=edition_code(NEW) else 0
        assert (obs['position']['dxPixels'],obs['position']['dyPixels'])==(0,expected_dy) and abs(b['glyphRows']-a['glyphRows'])<=1,'Unexpected meter geometry change'
    else:raise ValueError('No meter comparison specified for this pair of editions')
    intro=r.intro_tools();intro.tap(r.COPY,*intro.start_to_tips(r.COPY,'new'));intro.frame(r.COPY,'updated-hud',intro.HUD,intro.STICK)
    obs['gameplaySamples']=meter(r.COPY,'new-gameplay-meter.png');intro.tap(r.COPY,63,60);intro.frame(r.COPY,'updated-pause',intro.PAUSE,intro.OPTIONS)
    obs['credits']='Installed playlist contains only the blank entry; this readback does not measure wordmark visibility.'
    obs.update(channel='public OTA and production mod catalogue' if public else 'Prepublication same-key Android replacement; original pack retained, not a public mod download',previous=OLD,edition=NEW,statsTo=target if offered else obs['statsFrom'],family=FAMILY)
    if build_check:
        obs.update(channel='Build-time populated Stats upgrade. Not a release selection or OTA.',source=os.environ['GITHUB_SHA'],
                   run=int(os.environ['GITHUB_RUN_ID']),oldPlayer=before['sha256'],newPlayer=candidate['sha256'])
    obs['screens']={n:proof(r.OUT/n) for n in ('old-meter.png','new-meter.png','new-gameplay-meter.png','updated-pause.png')}
    (r.OUT/'joined-upgrade.json').write_text(json.dumps(obs,indent=2)+'\n');print('::notice title=Observed player to game update::'+json.dumps(obs,separators=(',',':')),flush=True)

if __name__=='__main__':
    sys.path.insert(0,str(ROOT/'1989/local-game'))
    import argparse,traceback
    p=argparse.ArgumentParser(description=__doc__);mode=p.add_mutually_exclusive_group();mode.add_argument('--public',action='store_true');mode.add_argument('--build-check',action='store_true');args=p.parse_args()
    try:run(args.public,args.build_check)
    except Exception:
        print('::error title=Installed-game upgrade::'+' | '.join(traceback.format_exc(limit=7).splitlines())[-2600:],flush=True);raise
