"""Exercise the release manager, Android Files and the newly signed game's real Unity screen.
Nothing installs over stock; nothing from a game APK or signing keystore is uploaded.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import traceback
import zipfile
from PIL import Image, ImageChops

HERE=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(HERE/'apk-check/ci'),str(HERE/'checks')]
sys.path.insert(0,str(HERE/'title-build/tools'))
from verify_export import verify
import device as ui
from content_menus import REFS, labels_match
from released_menu import foreground
from stock_info import inspect, sha256
from stock_surface import GAME, LAUNCH, CERT, install_stock

M='app.buffer.n1989.titlebuilder'; COPY='app.buffer.n1989.grannylegacy.custom'
D=Path(os.environ['RUNNER_TEMP'])/'title'; OUT=D/'out'; ORIGINAL=D.parent/'granny-legacy-v1.3.3.apk'; MANAGER=OUT/'1989-Title-Builder.apk'
TOOLS=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0'
TITLE=((878,51,1248,225),(1103,238,1248,296),(258,348,426,432),(268,552,389,604)); BELOW=(880,298,1251,364)
EXPORTED='1989-Subtitle-1.3.3.apk'; REMOTE='/sdcard/Download/'+EXPORTED

def adb(*args,timeout=50):return ui.adb(*args,timeout=timeout).decode(errors='replace').strip()
def shell(*args):return adb('shell',*args)
def snap(pkg):
    if foreground()!=pkg:return None
    b=ui.adb('exec-out','screencap','-p');return b if foreground()==pkg else None

def own(text, how='exact', timeout=45, direction=None, expected_error=False):
    end=time.monotonic()+timeout;i=0;nodes=[]
    while time.monotonic()<end:
        nodes=ui.tree();ours=[n for n in nodes if n.get('package')==M]
        for n in ours:
            if not expected_error and ui.label(n).startswith('Could not finish:'):raise RuntimeError(ui.label(n))
            labels=[n.get('text',''),n.get('content-desc','')]
            if n.get('enabled')=='true' and (text in labels if how=='exact' else any(s.startswith(text) for s in labels)):return n
        if direction and ours and i%3==1:
            up,down=(1170,455) if direction=='down' else (455,1170)
            shell('input','swipe','352',str(up),'352',str(down),'320')
        i+=1
    raise RuntimeError(f'Builder UI missing {text}: {ui.desc(nodes)}')

def start(pkg,activity):
    shell('am','force-stop',pkg)
    assert 'Status: ok' in adb('shell','am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000','-n',pkg+'/'+activity,timeout=100)

def open_builder():
    start(M,'app.buffer.n1989.Desk');ui.tap(own('Setup tab'));ui.tap(own('Build signed game copy'));own('Source: ',how='prefix')

class ReturnedHome(RuntimeError):pass

def get_frame(pkg,name,ref,boxes,detect_home=False):
    with Image.open(ref) as im:r=im.convert('L')
    end=time.monotonic()+135;last=None;home_since=None
    while time.monotonic()<end:
        b=snap(pkg)
        if b:
            last=b
            if Image.open(io.BytesIO(b)).size==(1440,720) and (scores:=labels_match(b,r,boxes)):
                (OUT/name).write_bytes(b);return b,scores
        if detect_home:
            if not b and foreground()=='com.google.android.apps.nexuslauncher':
                home_since=home_since or time.monotonic()
                if time.monotonic()-home_since>12:raise ReturnedHome('Unity cold launch returned Home: '+pkg)
            else:home_since=None
        time.sleep(1.5)
    if last:(OUT/'last-frame.png').write_bytes(last)
    raise RuntimeError('No matched in-game screen: '+name+'; foreground '+str(foreground()))

def title(pkg,name):
    # On some clean Google APIs images the first translated Unity process returns Home
    # before it initializes. Retry only this launcher exit, never a mismatching game frame.
    for attempt in (1,2):
        start(pkg,LAUNCH)
        try:b,scores=get_frame(pkg,name,REFS/'before-play.png',TITLE,detect_home=True);break
        except ReturnedHome:
            if attempt==2:raise

    with Image.open(io.BytesIO(b)) as im:mask=im.convert('L').crop(BELOW).point(lambda p:255 if p>=175 else 0,'1')
    return {'foreground':pkg,'frame':name,'launchAttempt':attempt,'originalTitleAndButtonsOverlap':scores,'belowTitleBright':mask.histogram()[-1]},mask

def save():
    ui.tap(own('Save signed APK',direction='down'));ui.wait(lambda n:ui.files(n) and n.get('text')==EXPORTED)
    if not any(ui.files(n) and (ui.label(n)=='Files in Downloads' or (n.get('resource-id','').endswith('/breadcrumb_text') and n.get('text')=='Downloads')) for n in ui.tree()):
        ui.tap(ui.wait(lambda n:ui.files(n) and n.get('content-desc') in ('Show roots','Open navigation drawer','Show locations')))
        ui.tap(ui.wait(lambda n:ui.files(n) and n.get('text')=='Downloads' and n.get('resource-id','').endswith('/title')))
    ui.tap(ui.wait(lambda n:ui.files(n) and n.get('enabled')=='true' and ui.label(n).upper()=='SAVE'))
    own('Saved signed APK.',how='prefix',timeout=100,direction='down')
    apk=D/'export.apk';adb('pull',REMOTE,apk,timeout=180);shell('rm',REMOTE);shell('am','broadcast','-a','android.intent.action.MEDIA_SCANNER_SCAN_FILE','-d','file://'+REMOTE);return apk

def identity(f):return inspect(TOOLS/'aapt',TOOLS/'apksigner',f)

def changed(apk,plain):
    def entries(z):return {p for p in z.namelist() if not re.fullmatch(r'META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|EC|RSA|DSA)|SIG-[^/]+)',p,re.I)}
    def checksum(z,k):
        with z.open(k) as f:return hashlib.file_digest(f,'sha256').digest()
    with zipfile.ZipFile(ORIGINAL) as z,zipfile.ZipFile(apk) as other:
        names=entries(z);assert names==entries(other) and len(other.namelist())==len(set(other.namelist()))
        diff=sorted(p for p in names if checksum(z,p)!=checksum(other,p));allow={'AndroidManifest.xml','resources.arsc'}
        if not plain:allow.add('assets/bin/Data/data.unity3d')
        assert set(diff)==allow,diff
    subprocess.run([TOOLS/'zipalign','-c','-P','16','4',apk],check=True)
    return diff

def run():
    stock=install_stock(ORIGINAL);assert not shell('pm','list','packages',COPY) and not shell('pm','list','packages',M)
    r={'run':int(os.environ['GITHUB_RUN_ID']),'source':os.environ['GITHUB_SHA'],'api':34,'stock':stock,'manager':identity(MANAGER),'region':BELOW,'conditions':[],'builds':[],
       'packSha256':{k:sha256(p) for k,p in [('example',D/'Legacy-Granny.roto'),('alternate',D/'North-Window.roto')]}}
    a,_=title(GAME,'00-stock.png');assert a['belowTitleBright']<60;r['conditions'].append(a)
    with zipfile.ZipFile(MANAGER) as z:
        assert not any(n.lower().endswith(('.roto','.1989project','.apk')) for n in z.namelist()), 'The builder must not contain a mod or a game'
    assert 'Success' in adb('install',MANAGER,timeout=150);ui.PKG=M
    for name in ('Legacy-Granny.roto','North-Window.roto'):ui.push(D/name,name)
    ui.push(MANAGER,'Not-the-game.apk');ui.push(ORIGINAL,'Original-1.3.3.apk')
    # A genuine but wrong APK must not produce an installable output, even for the no-subtitle build.
    open_builder();ui.tap(own('Choose original APK'));ui.file_row('Not-the-game.apk');own('Source: Selected APK document');ui.tap(own('Build signed APK',direction='down'))
    refusal=own('Could not finish: Choose the original Mobile 1.3.3 APK.',how='prefix',direction='down',expected_error=True)
    assert not any(n.get('package')==M and ui.label(n)=='Save signed APK' for n in ui.tree()) and not shell('pm','list','packages',COPY)
    r['incorrectApkRejected']=ui.label(refusal);ui.tap(own('Use installed game',direction='up',expected_error=True));own('Source: Installed game APK')
    signer=None;masks=[]
    for i,(value,name) in enumerate([('Legacy: Granny','01-subtitle.png'),('North Window','02-second.png'),(None,'03-plain.png')]):
        open_builder()
        if i==0:ui.tap(own('Choose subtitle .roto'));ui.file_row('Legacy-Granny.roto')
        elif i==1:
            ui.tap(own('Choose original APK'));ui.file_row('Original-1.3.3.apk');own('Source: Selected APK document')
            ui.tap(own('Choose subtitle .roto'));ui.file_row('North-Window.roto')
        else:ui.tap(own('Use original title',direction='down'))
        own('Subtitle: '+value if value else 'Title: original (no new line)',how='prefix')
        ui.tap(own('Build signed APK',direction='down'));own('Verified APK: '+(value or 'original title'),how='prefix',timeout=250,direction='down')
        if i==0:(OUT/'builder.png').write_bytes(snap(M))
        apk=save();info=identity(apk);assert info['package']==COPY and info['launcher']==LAUNCH and info['label']=='1989: Subtitle',info
        assert len(info['signerSha256'])==1 and info['signerSha256']!=[CERT]
        if signer is None:signer=info['signerSha256']
        assert info['signerSha256']==signer
        r['builds'].append({'sourceInput':'installed original' if i==0 else 'document selected through Android Files','subtitle':value,'apk':info,'differingEntriesExcludingSignatures':changed(apk,value is None),'sceneReadback':verify(apk,value)})
        assert 'Success' in adb('install',*(['-r'] if i else []),apk,timeout=180)
        a,mask=title(COPY,name);r['conditions'].append(a)
        if value:assert a['belowTitleBright']>125,(name,a);masks.append(mask)
        else:assert a['belowTitleBright']<60,a
        if i==0:
            assert foreground()==COPY;shell('input','tap','340','390');get_frame(COPY,'options.png',REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)))
    union=ImageChops.logical_or(*masks).histogram()[-1];both=ImageChops.logical_and(*masks).histogram()[-1];r['twoTextMaskIoU']=round(both/union,3);assert both/union<.75
    orig=shell('pm','path',GAME).removeprefix('package:');assert orig.startswith('/data/app/') and shell('sha256sum',orig).split()[0]==stock['sha256']
    a,_=title(GAME,'04-stock.png');assert a['belowTitleBright']<60;r['conditions'].append(a);r['installedStockStillExact']=True
    r['sha256']={p.name:sha256(p) for p in OUT.iterdir() if p.is_file()};(OUT/'record.json').write_text(json.dumps(r,indent=2)+'\n')

if __name__=='__main__':
    try:run()
    except Exception as e:
        print('::error title=Signed game device test::'+(' | '.join(traceback.format_exc(limit=5).splitlines())[-3100:]).replace('%','%25'),flush=True)
        if foreground() in (M,GAME,COPY):
            b=snap(foreground());
            if b and not (OUT/'last-frame.png').exists():(OUT/'last-frame.png').write_bytes(b)
        raise
