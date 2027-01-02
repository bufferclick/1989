"""Actual player flows on an empty Android 14 AVD. Only Android's own button installs an exported game."""
import json,math,os,re,sys,traceback,time,zipfile
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parents[2];sys.path[:0]=[str(HERE/'title-build/ci'),str(HERE/'wake-lab')]
sys.path.insert(0,str(HERE/'mod-studio/tools'))
import device_test as base
from device_test import ui,adb,shell,own,identity,sha256,install_stock,verify,LAUNCH,CERT
from read_wake import verify_clips
D=Path(os.environ['RUNNER_TEMP'])/'studio';OUT=D/'out';APK=D.parent/'granny-legacy-v1.3.3.apk';MANAGER=OUT/'1989.apk'
STATS_ACTIVITY='app.buffer.n1989.game.StatsActivity'
EDITION=(HERE/'mod-studio/version.txt').read_text().strip()
M=(D/'manager-package').read_text().strip();GAME=base.GAME;COPY='app.buffer.n1989.grannylegacy.modded'
base.M=M;base.OUT=OUT;base.D=D;base.COPY=COPY;ui.PKG=M
INSTALLERS={'com.android.packageinstaller','com.google.android.packageinstaller','com.android.permissioncontroller','com.google.android.permissioncontroller'}

def home(expected=EDITION):
    base.start(M,'app.buffer.n1989.studio.ModStudio')
    try:own('1989',timeout=18)
    except RuntimeError:
        nodes=ui.tree()
        # On a slow, newly booted Google APIs image only the unrelated Pixel Launcher can ANR.
        # Do not dismiss a game/manager error or treat an app crash as a passing check.
        if not any(n.get('package')=='android' and 'Pixel Launcher' in ui.label(n) and 'responding' in ui.label(n) for n in nodes):raise
        ui.tap(next(n for n in nodes if n.get('package')=='android' and n.get('resource-id','').endswith('/aerr_close')))
        base.start(M,'app.buffer.n1989.studio.ModStudio');own('1989')
    own(expected);own('made by Buffer')
def click(s):ui.tap(ui.control(s))
def add(f):click('Add mod');click('Choose .roto files');ui.file_row(f)
def more(s):click('More options');click(s)
def screen(f):
    data=ui.adb('exec-out','screencap','-p');assert data.startswith(b'\x89PNG');(OUT/f).write_bytes(data)
def count(n):return 'Sign Granny with '+('1 mod' if n==1 else f'{n} mods')
def pos(s):ui.tap(ui.wait(lambda n:n.get('package')==M and n.get('resource-id','').endswith('/button1') and ui.label(n).casefold()==s.casefold()))
def installer(n,text):return n.get('package') in INSTALLERS and ui.label(n).lower()==text.lower() and n.get('enabled')=='true'
def consent(label,allow=False,photo=None):
    def failed(n):return n.get('package')==M and ui.label(n).startswith('Could not finish:')
    node=ui.wait(lambda n:failed(n) or installer(n,label) or (allow and n.get('package')=='com.android.settings' and ui.label(n)=='Allow from this source'),timeout=320)
    if failed(node):raise AssertionError('Manager stopped before the Android installer: '+ui.label(node))
    if node.get('package')=='com.android.settings':
        ui.tap(node);shell('input','keyevent','KEYCODE_BACK');node=ui.wait(lambda n:installer(n,label),timeout=65)
    if photo:screen(photo)
    return node

def installed_copy(pkg):
    path=shell('pm','path',pkg).removeprefix('package:');assert path.startswith('/data/app/');f=D/'inspect.apk';adb('pull',path,str(f),timeout=140);return f

def tap_sign(n,confirm,photo=None):
    click(count(n));
    if n==0:pos('Sign plain copy')
    return consent(confirm,allow=True,photo=photo)

def opened_game(pkg):
    end=time.monotonic()+120
    while time.monotonic()<end:
        if base.foreground()==pkg:return
        time.sleep(.25)
    raise AssertionError('The installer returned, but 1989 did not launch the signed package: '+str(base.foreground()))

def verify_game(pkg,line,scale,label,icons,gravity=1,intro=False,stats=False):
    f=installed_copy(pkg);info=identity(f);assert info['label']==label and info['package']==pkg and info['launcher']==STATS_ACTIVITY and info['signerSha256']!=[CERT],info
    names=json.loads((HERE/'mod-studio/app/src/main/recipes/wake.json').read_text())['icons']
    with zipfile.ZipFile(APK) as stock,zipfile.ZipFile(f) as z:
        dex={n for n in stock.namelist() if re.fullmatch(r'classes[0-9]*[.]dex',n)};extra={n for n in z.namelist() if re.fullmatch(r'classes[0-9]*[.]dex',n)}-dex
        assert all(stock.read(n)==z.read(n) for n in dex) and len(extra)==1
        assert (b"meter=true" in z.read("assets/1989-game.properties"))==stats
        if extra:
            with zipfile.ZipFile(MANAGER) as player:assert z.read(extra.pop())==player.read('assets/frame-meter.bin')
        for path in names:assert (stock.read(path)==z.read(path))==(icons=='stock'),path
        if icons=='red':
            import io
            for path in names:
                im=Image.open(io.BytesIO(z.read(path))).convert('RGB');assert im.getpixel((im.width//2,im.height//2))==(188,32,44)
    from recipe import select,read,ASSET
    with zipfile.ZipFile(f) as z:data,_=select(z.read(ASSET),re.compile('globalgamemanagers'))
    bank=read(data['globalgamemanagers']);tm,=[o.read_typetree() for o in bank.objects.values() if o.type.name=='TimeManager'];assert tm['m_TimeScale']==scale
    physics,=[o.read_typetree() for o in bank.objects.values() if o.type.name=='PhysicsManager'];assert abs(physics['m_Gravity']['y']-(-9.81*gravity))<1e-5
    from read_intro import inspect_scene
    return {'frameMeter':stats,'introClocks':inspect_scene(f,intro,scale),'gravityY':physics['m_Gravity']['y'],'apk':info,'title':verify(f,line),'clips':verify_clips(APK,f,False),'timeScale':scale,'icons':icons,'autoOpened':True}

def option_prefix(prefix):ui.tap(own(prefix,how='prefix'))
def theme(s):more('Appearance');click(s);own(EDITION)
def brightness():
    import io
    # Measure page paper, not text: a centered sample now lands on the GitHub button.
    from statistics import median
    im=Image.open(io.BytesIO(ui.adb('exec-out','screencap','-p'))).convert('L')
    return median(im.getpixel((im.width//60, im.height*i//6)) for i in (2,3,4))

def intro_tools():
    import importlib.util
    path=HERE/'intro-lab';sys.path.insert(0,str(path));spec=importlib.util.spec_from_file_location('intro_device',path/'device.py');intro=importlib.util.module_from_spec(spec);spec.loader.exec_module(intro);intro.OUT=OUT
    return intro

def test():
    def missing():
        assert 'Success' in adb('install',MANAGER,timeout=150);home();own('0 mods loaded');own('Choose original APK');own('View on GitHub',direction='down');screen('no-game.png')
        if tuple(map(int,EDITION.split('.'))) >= (26,19):
            import published_mods
            published_mods.check(ui,screen,install=False)
            print('::notice title=Shipping player navigation::Add mod → Published mods → Details opened Double Saturation inside the permanent signed player; Back returned to the unchanged private library.',flush=True)
    stock=install_stock(APK,before_install=missing)
    from self_update import rehearse
    ui.push(OUT/'Legacy-Granny.roto','Legacy-Granny.roto');update=rehearse()
    home();own(count(0));own('Advanced settings');own('Granny: Legacy');own("Don't have any ROTO mods? Browse: 1989 mods")
    click('Add mod');own('Choose .roto files');own('Published mods');assert not any(ui.label(n) in ('Legacy: Granny',"Fast Intro mod") for n in ui.tree());screen('add.png');shell('input','keyevent','KEYCODE_BACK')
    for f in ('Legacy-Granny.roto','Fast-Intro.roto'):ui.push(OUT/f,f);add(f)
    own('2 mods loaded');own(count(2));own('Fast Intro');screen('loaded.png')
    title='Legacy: Granny, By Buffer, In use';speed="Fast Intro mod, By bufferclick, In use"
    def expect_order(expected):
        # The fixed footer and game preview are visible when the library itself is
        # partially scrolled out. Bring its first row into view before reading order.
        ui.control(expected[0],down=True)
        labels=[n.get('content-desc','') for n in ui.tree() if n.get('package')==M]
        observed=[s for s in labels if s in (title,speed)]
        assert observed==expected, f'Library order: expected {expected}; visible {labels}'
    expect_order([speed,title]);click(title);click('Move up');expect_order([title,speed]);click(title);click('Move down');expect_order([speed,title])
    theme('Dark');assert brightness()<70;screen('dark.png');theme('Light');assert brightness()>190;theme('System');shell('cmd','uimode','night','yes');home();assert brightness()<70;shell('cmd','uimode','night','no');home();assert brightness()>190
    more('Links and help');own('1989 guide');own('Website on GitHub');shell('input','keyevent','KEYCODE_BACK')
    # Cancellation leaves both the original and the verified private installation retry intact.
    ui.push(OUT/'Performance-Stats.roto','Performance-Stats.roto');add('Performance-Stats.roto');own(count(3))
    tap_sign(3,'Install','installer.png');ui.tap(ui.wait(lambda n:installer(n,'Cancel')));own('Install game');assert not shell('pm','list','packages',COPY)
    shell('setprop','log.tag.RotoFrameStats','DEBUG')
    click('Install game');ui.tap(consent('Install'));opened_game(COPY)
    try:base.get_frame(COPY,'game-two.png',base.REFS/'before-play.png',base.TITLE,detect_home=True)
    except base.ReturnedHome:base.start(COPY,STATS_ACTIVITY);base.get_frame(COPY,'game-two.png',base.REFS/'before-play.png',base.TITLE)  # already asserted automatic foreground handoff; Unity itself exited on first boot
    from game_settings import visual,meter
    menu_readings=meter(COPY,'performance-menu.png')
    from local_game import award,shop,colours,position,retained_layout
    normal=shop(COPY,'shop-off',0)
    # Do not cold-launch to imitate a restart: use the installation's auto-opened game,
    # then tap its Options > Restart Run > Yes and keep the SAME Unity process.
    intro=intro_tools()
    pid=shell('pidof',COPY);assert re.fullmatch(r'\d+',pid)
    played=intro.run_take(COPY,'signed-fresh',intro.start_to_tips(COPY,'signed'),pid)
    resume=intro.resume_roundtrip(COPY,'signed',pid)
    replay=intro.run_take(COPY,'signed-restart',intro.yes(COPY,'signed'),pid)
    for take in [played,replay]:assert take['secondsEntryToControl'] is not None and 0<take['secondsEntryToControl']<17 and take['gearResponded'] and {phase for _,phase in take['signals']}<= {'loaded','day','control'}, 'Unaccelerated intro or diagnostic signal in player build'
    intro.tap(COPY,945,493);intro.frame(COPY,'stats-gameplay-hud',intro.HUD,intro.STICK)
    readings=meter(COPY,'performance-stats.png')
    assert len(update['markedBeforeUpdate'])==2 and update['statsFrom']=='1.1' and update['updatedBundles'][-1]=='16978da8-36a3-4a52-a854-3304743086b3'
    with zipfile.ZipFile(OUT/'Performance-Stats.roto') as pack:
        assert json.loads(pack.read('manifest.json'))['version']=='1.2'
    layout=None; layout_issue=None
    try:layout=position(COPY,intro)
    except (AssertionError,RuntimeError,ValueError) as err:
        # Layout, wallet and rendering are independent. Retain every observation but
        # never mark the run releasable if a real layout move and retention was not observed.
        layout_issue=str(err);screen('layout-attempt.png');print('::warning title=Control position check::'+layout_issue[:700],flush=True)
    fov=visual(COPY,'chosen-fov',True,STATS_ACTIVITY,True)
    home();first=verify_game(COPY,'Legacy: Granny',1,'Fast Intro','mod',intro=True,stats=True)
    click('Performance Stats, By bufferclick, In use');click('Turn off');own(count(2))
    ui.tap(own('Edit game name and icon'));screen('advanced.png');option_prefix('App name:');edit=ui.wait(lambda n:n.get('package')==M and n.get('class')=='android.widget.EditText');ui.tap(edit);shell('input','text','NightRun');pos('Apply')
    img=D/'Red-icon.png';Image.new('RGB',(81,90),(188,32,44)).save(img);ui.push(img,img.name);ui.tap(own('Edit game name and icon'));option_prefix('App icon:');click('Choose image');ui.file_row(img.name);own('Game icon changed.',how='prefix')
    click(speed);click('Turn off');own(count(1));ui.push(OUT/'Low-gravity.roto','Low-gravity.roto');add('Low-gravity.roto');own(count(2))
    import shop_probe
    probe=shop_probe.build(D)
    for f in (probe,OUT/'Double-Saturation.roto'):ui.push(f,f.name);add(f.name)
    own(count(4));ui.tap(tap_sign(4,'Update'));opened_game(COPY)
    saturated=shop(COPY,'shop-saturated',0);moved=award(COPY);shop(COPY,'shop-awarded',1000,buy=True)
    saved=visual(COPY,'after-sign-fov',False,STATS_ACTIVITY);assert abs(saved['after']-fov['after'])<=2;home();own('NightRun');second=verify_game(COPY,'Legacy: Granny',1,'NightRun','red',gravity=.5)
    for label in (shop_probe.TITLE,'Double Saturation, By bufferclick, In use'):click(label);click('Turn off')
    ui.tap(own('Edit game name and icon'));option_prefix('App icon:');click('Use original game icon');ui.tap(own('Edit game name and icon'));option_prefix('App name:');ui.tap(ui.wait(lambda n:n.get('package')==M and ui.label(n).casefold()=='original game'));click('Low gravity, By Buffer, In use');click('Turn off');click(title);click('Turn off');own(count(0));ui.tap(tap_sign(0,'Update'));opened_game(COPY);restored=shop(COPY,'shop-restored',995,unlocked=True);colour=colours(normal,saturated,restored);retained_layout(COPY,intro,layout) if layout else None;home();own('Granny: Legacy');third=verify_game(COPY,None,1,'Granny: Legacy','stock')
    assert len({tuple(b['apk']['signerSha256']) for b in (first,second,third)})==1
    assert sha256(installed_copy(GAME))==stock['sha256'];assert not any(n.lower().endswith('.apk') for n in shell('ls','/sdcard/Download').splitlines())
    # OFF gets an independent empty game, not a data wipe. Returning to ON must
    # resume the exact original local profile rather than the last isolated package.
    ui.tap(ui.control('Global settings',down=False));own('Next sign makes an isolated game.',how='prefix');ui.tap(tap_sign(0,'Install'))
    until=time.monotonic()+120;isolated=None
    while time.monotonic()<until:
        current=base.foreground() or ''
        if re.fullmatch(r'app[.]buffer[.]n1989[.]mods[.]local[.]p[0-9a-f]{24}',current):isolated=current;break
        time.sleep(.4)
    assert isolated and isolated!=COPY; assert STATS_ACTIVITY in shell('cmd','package','resolve-activity','--brief',isolated);shop(isolated,'shop-isolated',0);home();ui.tap(ui.control('Global settings',down=False));more('Game file');own('Using the installed Granny: Legacy.',how='prefix');assert any(('Game copy ID: '+COPY+'.') in n.get('text','') for n in ui.tree());shell('input','keyevent','KEYCODE_BACK')
    from installed_copies import check as check_copy_selection
    selection=check_copy_selection(sys.modules[__name__],isolated)
    base.start(COPY,STATS_ACTIVITY);shop(COPY,'shop-global-again',995,unlocked=True)
    assert layout and not layout_issue,layout_issue or 'Missing moved control'
    r={'shopProbeSha256':sha256(probe),'controlPosition':layout,'isolatedPackage':isolated,'copySelection':selection,'saturation':colour,'goldMenu':moved,'shopBalances':[0,1000,995,995],'purchase':{'item':'Grandpa Option','cost':5,'restoredBalance':995},'statsSamples':readings,'menuStatsSamples':menu_readings,'savedFov':{'chosen':fov,'afterUpdate':saved},'resumeKeptClock':resume,'signedGameHUD':played,'restartGameHUD':replay,'api':34,'run':int(os.environ['GITHUB_RUN_ID']),'source':os.environ['GITHUB_SHA'],'manager':identity(MANAGER),'stockStillExact':True,'noPublicGameApk':True,'themeModes':['Dark','Light','System'],'systemFollowsNight':True,'priorityMoves':['up','down'],'builds':[first,second,third],'update':update};r['sha256']={p.name:sha256(p) for p in OUT.iterdir() if p.is_file()};(OUT/'record.json').write_text(json.dumps(r,indent=2)+'\n')

if __name__=='__main__':
    try:test()
    except Exception:
        print('::error title=Android player check::'+(' | '.join(traceback.format_exc(limit=6).splitlines())[-3300:]).replace('%','%25'),flush=True);screen('last-frame.png');raise
