"""Player-facing test: only the logger is installed. The selected game recording was made separately."""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import traceback
import xml.etree.ElementTree as ET

PKG='app.buffer.n1989.playtest'; GAME='com.OmegaMegaGigalIntel.GrannyLegacy'; CONTROL='app.buffer.n1989.checkfixture'
STOCK='1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c'
CERT='d3c47cabef7a88f5f80298d37e3579acc91aeb7b96755263cc21602e70d12211'
WORK=Path(os.environ['RUNNER_TEMP'])/'checker'; OUT=WORK/'out'; APP=OUT/'1989-Playtest-Log-1.1.apk'; WINDOW='/data/local/tmp/checker-window.xml'

def adb(*a,timeout=35):return subprocess.check_output(['adb',*map(str,a)],timeout=timeout)
def shell(*a):return adb('shell',*a)
def tree():
    if b'dumped to' not in shell('uiautomator','dump',WINDOW):return []
    return list(ET.fromstring(shell('cat',WINDOW)).iter('node'))
def files(n):return n.get('package','').endswith('documentsui')
def label(n):return n.get('text') or n.get('content-desc','')
def desc(nodes):return [(n.get('resource-id','').split('/')[-1],label(n)[:120]) for n in nodes if label(n)][:32]
def tap(n):
    x,y,xx,yy=map(int,re.findall(r'-?\d+',n.get('bounds')));assert xx>x and yy>y
    shell('input','tap',str((x+xx)//2),str((y+yy)//2))
def find(nodes,pred):return next((n for n in nodes if pred(n)),None)
def wait(pred,timeout=40):
    end=time.monotonic()+timeout; nodes=[]
    while time.monotonic()<end:
        nodes=tree();n=find(nodes,pred)
        if n is not None:return n
    raise AssertionError('Expected UI not present: '+str(desc(nodes)))
def own(s):
    try:return wait(lambda n:n.get('package')==PKG and label(n)==s and n.get('enabled')=='true')
    except AssertionError as e:raise AssertionError(f'Checker label {s}: {e}') from e

def cancel_dialog(expected):
    # First Back may dismiss the keyboard without leaving the save dialog. Do not press Back
    # again unless DocumentsUI is still visible. Never send it after the checker regains focus.
    for _ in range(5):
        nodes=tree()
        if find(nodes,lambda n:n.get('package')==PKG and label(n)==expected) is not None:return
        if any(files(n) for n in nodes):shell('input','keyevent','KEYCODE_BACK')
    own(expected)
def push(p,name):
    path='/sdcard/Download/'+name;adb('push',p,path,timeout=180);shell('am','broadcast','-a','android.intent.action.MEDIA_SCANNER_SCAN_FILE','-d','file://'+path)
def file_row(name, *, return_to=None):
    # Tap the actual list item, not the preview icon/name in a changing Recents grid. Some
    # Files layouts stay in a selection mode that needs the visible Open/Select action.
    owner = PKG if return_to is None else return_to  # An in-game picker returns to Unity, not the manager.
    attempts=0;scrolls=0;nodes=[];end=time.monotonic()+65
    while time.monotonic()<end:
        nodes=tree(); fs=[n for n in nodes if files(n)]
        if not fs:
            if attempts and any(n.get('package')==owner for n in nodes):return
            continue
        if attempts:
            confirm=find(fs,lambda n:n.get('enabled')=='true' and (label(n).lower() in ('open','select','done') or n.get('resource-id','').split('/')[-1] in ('action_menu_select','button_select')))
            if confirm is not None:tap(confirm);continue
        rows=find(fs,lambda n:n.get('content-desc')=='List view' and n.get('enabled')=='true')
        if not attempts and rows is not None:tap(rows);continue
        row=find(fs,lambda n:n.get('text')==name and n.get('enabled')=='true')
        if row is not None:
            # nodes came from the same single UI hierarchy dump, so bounds and ancestors match.
            parents={child:parent for parent in nodes for child in parent};hit=row
            while hit in parents and not (hit.get('clickable')=='true' or hit.get('resource-id','').endswith('/item_root')):hit=parents[hit]
            if hit.get('clickable')!='true' and not hit.get('resource-id','').endswith('/item_root'):hit=row
            if attempts%2==0:tap(hit)
            else:
                x,y,xx,yy=map(int,re.findall(r'-?\d+',hit.get('bounds')));x=str((x+xx)//2);y=str((y+yy)//2);shell('input','swipe',x,y,x,y,'800')
            attempts+=1;time.sleep(.45);continue
        # A long Downloads directory is virtualized. Reopening its drawer over and
        # over never exposes a file below the fold. Scroll only the document list,
        # never a storage-root drawer, another app or one of the category chips.
        in_downloads=any(n.get('text')=='Files in Downloads' or n.get('content-desc')=='Files in Downloads' or
                         (n.get('text')=='Downloads' and n.get('resource-id','').endswith('/breadcrumb_text')) for n in fs)
        if not attempts and in_downloads:
            listing=find(fs,lambda n:n.get('scrollable')=='true' and (n.get('resource-id','').endswith('/dir_list') or 'RecyclerView' in n.get('class','') or n.get('class')=='android.widget.ListView'))
            if listing is not None:
                l,t,u,b=map(int,re.findall(r'-?\d+',listing.get('bounds')))
                if b-t>190:
                    x=(l+u)//2;y1=t+(b-t)*4//5;y2=t+(b-t)//5
                    if scrolls//4%2:y1,y2=y2,y1
                    shell('input','swipe',str(x),str(y1),str(x),str(y2),'300');scrolls+=1;continue
        downloads=find(fs,lambda n:n.get('text')=='Downloads' and n.get('resource-id','').endswith('/title'))
        if downloads is not None:tap(downloads);continue
        drawer=find(fs,lambda n:n.get('content-desc') in ('Show roots','Open navigation drawer','Show locations'))
        if drawer is not None:tap(drawer)
    raise AssertionError(f'Files did not return {name} after {attempts} row presses: '+str(desc(nodes)))
def inspect(name,partial=False):
    tap(own('Choose APK'));file_row(name);ready=own('Partial report' if partial else 'Report ready');assert ready is not None

def save(labelname):
    tap(own('Save logs.txt'))
    wait(lambda n:files(n) and n.get('text')=='logs.txt')
    # The local save panel usually already shows Downloads. Opening its drawer again can
    # select the toolbar heading instead of the root. Navigate only if necessary.
    if not any(files(n) and label(n)=='Files in Downloads' for n in tree()):
        tap(wait(lambda n:files(n) and n.get('content-desc') in ('Show roots','Open navigation drawer','Show locations')))
        tap(wait(lambda n:files(n) and n.get('text')=='Downloads' and n.get('resource-id','').endswith('/title')))
    tap(wait(lambda n:files(n) and n.get('enabled')=='true' and label(n).upper()=='SAVE'))
    own('Report saved'); dest=OUT/(labelname+'-logs.txt'); adb('pull','/sdcard/Download/logs.txt',dest); result=dest.read_text()
    shell('rm','/sdcard/Download/logs.txt'); shell('am','broadcast','-a','android.intent.action.MEDIA_SCANNER_SCAN_FILE','-d','file:///sdcard/Download/logs.txt');return result

def fields(report,*expected):
    for s in expected:
        if s not in report:raise AssertionError('Missing '+s+' in '+report[:3400])
    for s in ('content://','/storage/','/sdcard/','file://','/data/user/','Build.FINGERPRINT'):
        assert s not in report,s
    assert len(report)<32768

def move_to(pred,down):
    for _ in range(7):
        nodes=tree();item=find(nodes,pred)
        if item is not None:return item
        area=find(nodes,lambda n:n.get('package')==PKG and n.get('scrollable')=='true')
        if area is None:continue
        l,t,r,b=map(int,re.findall(r'-?\d+',area.get('bounds')));x=str((l+r)//2);a=t+(b-t)//5;z=b-(b-t)//5
        shell('input','swipe',x,str(z if down else a),x,str(a if down else z),'280')
    raise AssertionError('Control not visible: '+str(desc(nodes)))

def control(name,down=True):
    return move_to(lambda n:n.get('package')==PKG and name in (n.get('text'),n.get('content-desc')) and n.get('enabled')=='true',down)

def enter_note(text,kind=None):
    assert re.fullmatch(r'[A-Za-z0-9 ]+',text)
    if kind:
        tap(move_to(lambda n:n.get('package')==PKG and n.get('content-desc')=='Marker category',True))
        tap(wait(lambda n:n.get('text')==kind and n.get('enabled')=='true'))
    tap(move_to(lambda n:n.get('package')==PKG and n.get('class')=='android.widget.EditText',True));shell('input','text',text.replace(' ','%s'))
    # On this disposable UI-test device, dismiss the keyboard only if it is actually shown.
    if b'mInputShown=true' in shell('dumpsys','input_method'):shell('input','keyevent','KEYCODE_BACK')
    tap(control('Add marker'));wait(lambda n:n.get('package')==PKG and ('Player markers:' in label(n) and text in label(n) or label(n)=='Marker added'))

def review_stock_clip():
    clip=Path('1989/checks/results/mobile-1.3.3/play-menu/play-menu.mp4');observed=json.loads((clip.parent/'observation.json').read_text());sha=hashlib.sha256(clip.read_bytes()).hexdigest()
    assert observed['stockSha256']==STOCK and sha==observed['sha256'][clip.name]
    bad=WORK/'invalid-clip.mp4';bad.write_bytes(b'Not a video');push(clip,clip.name);push(bad,bad.name)
    # A bad document cannot be accepted as a usable timeline, or erase the existing APK report.
    tap(own('Review a recording'));file_row(bad.name)
    wait(lambda n:n.get('package')==PKG and ('Could not read this local MP4' in label(n) or 'Choose an MP4 with a video track' in label(n)))
    assert not any(n.get('text')=='Use timeline' and n.get('enabled')=='true' for n in tree())
    shell('input','keyevent','KEYCODE_BACK');own('Review cancelled. Previous report unchanged.')
    tap(own('Review a recording'));file_row(clip.name);own('Frame ready')
    enter_note('Stock title shows Play');enter_note('Remove this test marker');tap(control('Undo last'));control('Last marker removed',False)
    for ms in range(1000,7001,1000):
        tap(control('+1 s',False));wait(lambda n:n.get('package')==PKG and label(n).startswith(f'Position 00:{ms//1000:02d}.000 /'))
    control('Frame ready',False);enter_note('Options shows Visuals and Difficulty Normal',kind='Visible result')
    (OUT/'review-screen.png').write_bytes(adb('exec-out','screencap','-p'));tap(control('Use timeline',False));own('Timeline included · ready to save')
    log=save('playtest');fields(log,'APK SHA-256: '+STOCK,'Package: '+GAME,'Video SHA-256: '+sha,'AUTOMATIC VISUAL SAMPLES',
      '00:00.000 | baseline','PLAYER ANNOTATIONS | 2','00:00.000 | Screen | Stock title shows Play','00:07.000 | Visible result | Options shows Visuals and Difficulty Normal','not a live trace','Folder or in-game menu-text import: UNKNOWN')
    assert 'Remove this test marker' not in log and clip.name not in log
    n,total=map(int,re.search(r'AUTOMATIC VISUAL SAMPLES \| (\d+)/(\d+) frames decoded',log).groups());assert 9<=n==total<=91
    assert re.search(r'\| (?:sample|visual change candidate) \| mean delta [1-9]\d*/255',log),'No measurable image change in known changing clip'
    return dict(videoSha256=sha,originRun=observed['run'],decoded=n,planned=total,manualMarkerOffsetsMs=[0,7000],undoVerified=True,invalidVideoRejected=True)

def run():
    s=WORK/'granny-legacy-v1.3.3.apk'; ctrl=WORK/'declared.apk'; junk=WORK/'not-an-apk.txt';junk.write_text('Not an APK. A test, not a game file.\n')
    shell('input','keyevent','KEYCODE_WAKEUP');shell('wm','dismiss-keyguard');shell('mkdir','-p','/sdcard/Download')
    for pkg in (GAME,CONTROL):assert not shell('pm','list','packages',pkg).strip()
    adb('install',APP);push(s,'granny-legacy-v1.3.3.apk');push(ctrl,'declared.apk');push(junk,'not-an-apk.txt')
    shell('am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-n',PKG+'/app.buffer.n1989.apkcheck.CheckActivity');own('Choose APK')
    tap(own('Choose APK'));wait(files);cancel_dialog('Selection cancelled.')
    inspect('granny-legacy-v1.3.3.apk')
    # Cancelled save must leave the exact report available for another export.
    tap(own('Save logs.txt'));wait(lambda n:files(n) and n.get('text')=='logs.txt');cancel_dialog('Save cancelled. Your report is still here.')
    (OUT/'stock-preview.png').write_bytes(adb('exec-out','screencap','-p'));stock=save('stock')
    fields(stock,'APK bytes: 301250979','APK SHA-256: '+STOCK,'Reference Mobile 1.3.3 bytes: exact match','Package: '+GAME,'Version: 1.3.3 (code 1)','SDK: min 22, target 36','Signer certificate SHA-256: '+CERT,
           'Installed game comparison: not visible or not installed','ROTO API metadata: absent','Menu subtitle metadata: absent','v1 slot not advertised','Exported launcher activities: 1','Exported document/share/link activities: 0','Exported Android DocumentsProviders: 0',
           'Asset files: 11','Loose mod/overlay name candidates: 0','Bundled .roto asset names: 0','Packaged native ABIs: arm64-v8a, armeabi-v7a','Unity layout observed: true','IL2CPP library name observed: true','Folder or in-game menu-text import: UNKNOWN','Subtitle actually rendered: NOT TESTED')
    clip_result=review_stock_clip()
    inspect('declared.apk');declared=save('control');fields(declared,'Package: '+CONTROL,'not an exact match','ROTO API metadata: 1','Menu subtitle metadata: true','v1 slot advertised; display not verified',
        'Exported document/share/link activities: 1','Exported Android DocumentsProviders: 1','Exported launcher activities: 0','Loose mod/overlay name candidates: 1','Bundled .roto asset names: 1','Unity layout observed: false','Folder or in-game menu-text import: UNKNOWN')
    assert 'PLAYTEST RECORDING' not in declared, 'Replacing the APK carried forward an unrelated timeline'
    inspect('not-an-apk.txt',partial=True);invalid=save('invalid');fields(invalid,'Archive: unreadable ZIP or outside checker limits','Manifest and layout unknown','NOT TESTED');assert 'v1 slot not advertised' not in invalid and 'ROTO API metadata: absent' not in invalid
    for pkg in (GAME,CONTROL):assert not shell('pm','list','packages',pkg).strip()
    signer=re.search(r'Signer #1 certificate SHA-256 digest: ([0-9a-f]{64})',(WORK/'signer.txt').read_text()).group(1)
    record={'checkerPackage':PKG,'version':'1.1','minSdk':28,'deviceApi':int(shell('getprop','ro.build.version.sdk')),'checkerSha256':hashlib.sha256(APP.read_bytes()).hexdigest(),'checkerBytes':APP.stat().st_size,'checkerSignerSha256':signer,
      'gameInstalledOrRun':False,'declarationFixtureInstalledOrRun':False,'selectionCancelled':True,'saveCancelledThenRetried':True,'exportsViaAndroidFiles':['stock','playtest','control','invalid'],'playtest':clip_result,'suggestedFilename':'logs.txt','stockComparedToIndependentReference':True,'permissionsRequested':[],'commit':os.environ['GITHUB_SHA'],'run':int(os.environ['GITHUB_RUN_ID'])}
    (OUT/'device.json').write_text(json.dumps(record,indent=2)+'\n');print('Verified real Files selections and exported text:',record,flush=True)
if __name__=='__main__':
    try:run()
    except Exception as e:
        where=' > '.join(f'{v.name}:{v.lineno}' for v in traceback.extract_tb(e.__traceback__)[-6:]);s=(where+': '+str(e)).replace('%','%25').replace('\n','%0A').replace('\r','%0D');print('::error title=Checker device test::'+s[:3800],flush=True);raise
