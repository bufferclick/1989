"""Real Android import/sign/export. No game code injection, account credentials or network login."""
import hashlib,io,json,os,re,subprocess,sys,time,traceback,zipfile
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parents[2];sys.path[:0]=[str(HERE/'title-build/ci'),str(HERE/'wake-lab')]
import device_test as base
from device_test import ui,adb,shell,snap,own,foreground,get_frame,REFS,TITLE,identity,sha256,install_stock,verify,LAUNCH,CERT,TOOLS
from catalog_pages import SPECS
from read_wake import verify_clips
from wake_video import measure_gameplay
M='app.buffer.n1989.modstudio';GAME=base.GAME;COPY='app.buffer.n1989.grannylegacy.modded';D=Path(os.environ['RUNNER_TEMP'])/'studio';OUT=D/'out';APK=D.parent/'granny-legacy-v1.3.3.apk';MANAGER=OUT/'1989-Mod-Studio.apk'
base.M=M;base.OUT=OUT;base.D=D;base.COPY=COPY;ui.PKG=M

def home():base.start(M,'app.buffer.n1989.studio.ModStudio');own('Mod Studio')
def click(text,direction='down'):ui.tap(ui.control(text,down=direction=='down'))
def button(n):return 'Sign Granny with '+('1 mod' if n==1 else str(n)+' mods')
def shot(pkg,name):b=snap(pkg);assert b;(OUT/name).write_bytes(b)
def verify_diff(apk,speed,subtitle,custom):
    def entries(z):return {p for p in z.namelist() if not re.fullmatch(r'META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|EC|RSA|DSA)|SIG-[^/]+)',p,re.I)}
    def digest(z,n):
        with z.open(n) as f:return hashlib.file_digest(f,'sha256').digest()
    with zipfile.ZipFile(APK) as orig,zipfile.ZipFile(apk) as z:
        names=entries(orig);assert names==entries(z) and len(z.namelist())==len(set(z.namelist()));diff=sorted(p for p in names if digest(orig,p)!=digest(z,p));changed={'AndroidManifest.xml','resources.arsc'}
        pics=json.loads((HERE/'mod-studio/app/src/main/assets/wake.json').read_text())['icons']
        if speed:
            changed.update(pics)
            with zipfile.ZipFile(D/'Morning.roto' if custom else OUT/'Buffers-Speedrun.roto') as pack:src=Image.open(io.BytesIO(pack.read('overlay/app/icon.png'))).convert('RGBA')
            for name,dims in pics.items():
                im=Image.open(io.BytesIO(z.read(name))).convert('RGBA');assert im.size==tuple(dims) and im.getpixel((0,0))==src.getpixel((0,0)) and im.getpixel((im.width//2,im.height//2))==src.getpixel((128,128))
        if speed or subtitle:changed.add('assets/bin/Data/data.unity3d')
        assert set(diff)==changed,diff
    subprocess.run([TOOLS/'zipalign','-c','-P','16','4',apk],check=True);return diff

def build(n,speed,line,update,name,report,custom=False):
    pkg='app.buffer.n1989.mods.morning' if custom else COPY
    label="Buffer's Speedrun mod" if speed else '1989: Mod Game'
    print('Signing',name,flush=True);click(button(n))
    if n==0:ui.tap(ui.wait(lambda v:v.get('package')==M and v.get('resource-id','').endswith('/button1') and ui.label(v).casefold()=='sign plain copy'))
    own('Save signed APK',timeout=270,direction='down');shot(M,'signed-'+name+'.png')
    base.EXPORTED='MyCoolMod.apk' if custom else 'Buffers-Speedrun.apk' if speed else '1989-Modded-Granny.apk';base.REMOTE='/sdcard/Download/'+base.EXPORTED
    apk=base.save();info=identity(apk);assert info['label']==label and info['package']==pkg and info['launcher']==LAUNCH and len(info['signerSha256'])==1 and info['signerSha256']!=[CERT],info
    report['builds'].append(dict(signButton=button(n),file=base.EXPORTED,apk=info,differences=verify_diff(apk,speed,line,custom),title=verify(apk,line),wake=verify_clips(APK,apk,speed)))
    assert 'Success' in adb('install',*(['-r'] if update else []),apk,timeout=180);state,_=base.title(pkg,'game-'+name+'.png');assert (state['belowTitleBright']>150)==bool(line);report['frames'].append(state)

def test():
    stock=install_stock(APK);assert not shell('pm','list','packages',COPY) and not shell('pm','list','packages',M)
    r={'source':os.environ['GITHUB_SHA'],'run':int(os.environ['GITHUB_RUN_ID']),'api':34,'stock':stock,'manager':identity(MANAGER),'builds':[],'frames':[],'gameplay':{}}
    r['frames'].append(base.title(GAME,'stock.png')[0])
    assert 'Success' in adb('install',MANAGER,timeout=150);ui.push(OUT/'Buffers-Speedrun.roto','Buffers-Speedrun.roto');ui.push(OUT/'Legacy-Granny.roto','Legacy-Granny.roto')
    home();own('0 mods loaded');own(button(0));shot(M,'empty.png');click('Add .roto files');ui.file_row('Legacy-Granny.roto');own('1 mod loaded');own(button(1));click('Add .roto files');ui.file_row('Buffers-Speedrun.roto');own('2 mods loaded');own(button(2));shot(M,'loaded.png')
    build(2,True,'Legacy: Granny',False,'two',r)
    # Only open the title's visible Game Jolt badge in this clean copy. No tokens, form submission, or account read.
    time.sleep(4);assert foreground()==COPY;shell('input','tap','1368','641');time.sleep(3);r['loginProbe']={'foreground':foreground(),'tap':'Game Jolt badge on a matched title','credentialsEntered':False,'authenticationVerified':False}
    if foreground()==COPY:shot(COPY,'login-panel.png')
    base.title(COPY,'reopened.png');r['gameplay']['fast']=measure_gameplay(COPY,OUT,'fast')
    home();click('Legacy: Granny');click('Disable');own(button(1));build(1,True,None,True,'wake-only',r)
    home();click("Buffer's Speedrun mod");click('Disable');own('2 mods loaded');own(button(0));build(0,False,None,True,'plain',r)
    home();ui.push(OUT/'Buffers-Speedrun.roto','Duplicate.roto');click('Add .roto files');ui.file_row('Duplicate.roto');own('Not loaded: Already imported:',how='prefix');own(button(0))
    # Enable Speedrun again without rebuilding, then import a higher-priority project
    # supplying the very same three slots. Two enabled + one disabled, only ONE applied.
    click("Buffer's Speedrun mod");click('Enable');own(button(1));ui.push(D/'Morning.roto','Morning.roto');click('Add .roto files',direction='up');ui.file_row('Morning.roto');own('3 mods loaded',direction='up');own(button(1));shot(M,'conflicts.png')
    build(1,True,None,False,'project',r,custom=True);r['conflictTest']={'loaded':3,'enabled':2,'applied':1,'winner':'buffer.morning','compilerRun':51371309805,'packSha256':sha256(D/'Morning.roto')}
    r['frames'].append(base.title(GAME,'stock-again.png')[0]);r['gameplay']['stock']=measure_gameplay(GAME,OUT,'stock')
    assert len({tuple(b['apk']['signerSha256']) for b in r['builds']})==1
    orig=shell('pm','path',GAME).removeprefix('package:');assert orig.startswith('/data/app/') and shell('sha256sum',orig).split()[0]==stock['sha256'];r['stockStillExact']=True
    r['sha256']={p.name:sha256(p) for p in OUT.iterdir() if p.is_file()};(OUT/'record.json').write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':
    try:test()
    except Exception:
        print('::error title=Studio Android test::'+(' | '.join(traceback.format_exc(limit=6).splitlines())[-3200:]).replace('%','%25'),flush=True)
        if foreground() in (M,GAME,COPY) and not (OUT/'last-frame.png').exists():shot(foreground(),'last-frame.png')
        raise
