"""Install only the two non-stock lab APKs. Drive real Files, game input and foreground captures."""
from pathlib import Path
import hashlib
import json
import os
import re
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'1989/apk-check/ci'))
from device import adb, shell, tree, wait, find, files, label, desc, tap, push  # Android UI primitives
sys.path.insert(0,str(ROOT/'1989/checks'))
from released_menu import foreground

M='app.buffer.n1989.fileslab'; R='app.buffer.lanternroom'; STOCK='com.OmegaMegaGigalIntel.GrannyLegacy'
D=Path(os.environ['RUNNER_TEMP'])/'picker'; OUT=D/'out'; PACK=OUT/'Lantern-Shift.roto'

def own(pkg,s):
    try: return wait(lambda n:n.get('package')==pkg and label(n)==s and n.get('enabled')=='true')
    except AssertionError as e: raise AssertionError(f'{pkg}: {s}: {e}') from e

def launch(pkg,cold=False):
    if cold:shell('am','force-stop',pkg)
    activity='/.Room' if pkg==R else '/.DeskActivity'
    assert b'Status: ok' in shell('am','start','-W','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-f','0x10200000','-n',pkg+activity)

def in_root(root):
    # A first-time root refresh can reorder the drawer underneath a tap. Get a settled row
    # (including the same bounds in successive dumps), then verify the visible breadcrumb.
    for attempt in range(3):
        tap(wait(lambda n:files(n) and n.get('content-desc') in ('Show roots','Open navigation drawer','Show locations')))
        test=lambda n:files(n) and n.get('text')==root and n.get('resource-id','').endswith('/title')
        target=wait(test);bounds=target.get('bounds');target=wait(lambda n:test(n) and n.get('bounds')==bounds)
        tap(target); end=time.monotonic()+11
        while time.monotonic()<end:
            ns=tree()
            if any(files(n) and ((n.get('resource-id','').endswith('/breadcrumb_text') and label(n)==root)
                   or label(n) in ('Files in '+root,'Files on '+root)) for n in ns):return
        print('Root selection did not settle on',root,desc(ns)[:7],flush=True)
    raise AssertionError('Could not enter '+root+' through the Files drawer: '+str(desc(ns)))

def pick(pkg,button,root,doc):
    tap(own(pkg,button)); in_root(root)
    attempts=0; end=time.monotonic()+55; nodes=[]
    while time.monotonic()<end:
        nodes=tree();fs=[n for n in nodes if files(n)]
        if not fs:
            if attempts and any(n.get('package')==pkg for n in nodes):return
            continue
        if attempts:
            confirm=find(fs,lambda n:n.get('enabled')=='true' and (label(n).lower() in ('open','select','done') or n.get('resource-id','').split('/')[-1] in ('action_menu_select','button_select')))
            if confirm is not None:tap(confirm);continue
        switch=find(fs,lambda n:n.get('content-desc')=='List view')
        if switch is not None and not attempts:tap(switch);continue
        row=find(fs,lambda n:n.get('text')==doc and n.get('enabled')=='true')
        if row is not None:
            if root=='1989 File Desk':assert all(label(n) not in ('subtitle.txt','manifest.json','Lantern-Shift.roto') for n in fs)
            parents={child:parent for parent in nodes for child in parent};hit=row
            while hit in parents and hit.get('clickable')!='true' and not hit.get('resource-id','').endswith('/item_root'):hit=parents[hit]
            if hit.get('clickable')!='true' and not hit.get('resource-id','').endswith('/item_root'):hit=row
            if attempts%2==0:tap(hit)
            else:
                l,t,r,b=map(int,re.findall(r'-?\d+',hit.get('bounds')));x=str((l+r)//2);y=str((t+b)//2);shell('input','swipe',x,y,x,y,'800')
            attempts+=1;time.sleep(.4)
    raise AssertionError(f'{doc} did not return to {pkg}: '+str(desc(nodes)))

def assert_no_subtitle():
    assert not any(n.get('package')==R and label(n) in ('Legacy: Granny','Midnight Bell') for n in tree())

def frame(pkg,name):
    end=time.monotonic()+12;seen=None
    while time.monotonic()<end:
        seen=foreground()
        if seen==pkg:
            b=adb('exec-out','screencap','-p');assert b.startswith(b'\x89PNG\r\n\x1a\n'), 'Invalid device PNG'
            if foreground()==pkg:
                (OUT/name).write_bytes(b);return
        time.sleep(.5)
    raise AssertionError(f'{name}: foreground was {seen!r}, not {pkg}')

def solve(order,wrong):
    tap(own(R,wrong));own(R,'Wrong order · door closed')
    for i,s in enumerate(order):tap(own(R,s));own(R,'Door open' if i==2 else f'Lanterns lit: {i+1} / 3')

def ensure_title(text):
    b=lambda n:list(map(int,re.findall(r'-?\d+',n.get('bounds'))))
    title=b(own(R,'Lantern Room')); line=b(own(R,text));assert line[1]>=title[3] and line[3]>line[1];own(R,'PLAYABLE TEST CONTROL · NOT GRANNY')

def run():
    assert os.environ['RUNNER_ENVIRONMENT']=='github-hosted' and shell('getprop','ro.kernel.qemu').strip()==b'1' and shell('getprop','ro.build.version.sdk').strip()==b'34'
    installed=lambda:set(shell('pm','list','packages').decode().splitlines());assert {f'package:{p}' for p in (STOCK,'app.buffer.n1989',M,R)}.isdisjoint(installed())
    shell('wm','size','900x1800');shell('wm','density','280');shell('input','keyevent','KEYCODE_WAKEUP');shell('wm','dismiss-keyguard');shell('settings','put','system','screen_off_timeout','600000');shell('mkdir','-p','/sdcard/Download')
    for apk in ('1989-File-Desk.apk','Lantern-Room.apk'):assert b'Success' in adb('install',OUT/apk,timeout=120)
    badpack=D/'not-a-pack.txt';badpack.write_text('not a pack');badcard=D/'bad-card.json';badcard.write_text('{"schema":1,"order":[]}')
    for path in (PACK,D/'Second-Card.roto',badcard,badpack):push(path,path.name)
    default=['Hall','Cellar','Loft']; changed=['Loft','Hall','Cellar']; variant=['Cellar','Loft','Hall']
    launch(R);own(R,'Built-in route');own(R,' → '.join(default));assert_no_subtitle();frame(R,'off.png');solve(default,'Loft')
    launch(M);own(M,'Nothing offered');pick(M,'Import .roto','Downloads',badpack.name);own(M,'Pack not imported. Check its format, size or duplicate ID.');own(M,'No packs imported')
    pick(M,'Import .roto','Downloads',PACK.name);own(M,'Nothing offered');tap(own(M,'Offer lantern.json'));own(M,'Offered: lantern.json')
    launch(R);own(R,'Built-in route');assert_no_subtitle();pick(R,'Choose lantern card','1989 File Desk','lantern.json');own(R,'Selected file route');ensure_title('Legacy: Granny');own(R,' → '.join(changed));frame(R,'on.png');solve(changed,'Hall')
    launch(R,cold=True);own(R,'Selected file route');ensure_title('Legacy: Granny');own(R,' → '.join(changed))
    pick(R,'Choose lantern card','Downloads',badcard.name);own(R,'Rejected card. Prior selection unchanged.');ensure_title('Legacy: Granny')
    launch(M);o=wait(lambda n:n.get('package')==M and re.search(r'\b[1-9]\d* read opens \(not proof of display\)',label(n))); counted=int(re.search(r'(\d+) read opens',label(o))[1]);frame(M,'offered.png');tap(own(M,'Disable Lantern Shift'));own(M,'Nothing offered')
    launch(R,cold=True);own(R,'File unavailable · built-in route');own(R,' → '.join(default));assert_no_subtitle();frame(R,'off-again.png');solve(default,'Loft')
    # Fresh pack and offer must not inherit the retired URI or be silently applied.
    launch(M);pick(M,'Import .roto','Downloads','Second-Card.roto');tap(own(M,'Offer lantern.json'));own(M,'Offered: lantern.json')
    launch(R,cold=True);own(R,'File unavailable · built-in route');assert_no_subtitle()
    pick(R,'Choose lantern card','1989 File Desk','lantern.json');ensure_title('Midnight Bell');own(R,' → '.join(variant));solve(variant,'Loft');tap(own(R,'Forget card'));own(R,'Selection cleared.');own(R,'Built-in route');assert_no_subtitle()
    assert ('package:'+STOCK) not in installed() and 'package:app.buffer.n1989' not in installed()
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();signer=lambda m:re.search(r'Signer #1 certificate SHA-256 digest: ([a-f0-9]{64})',(D/(m+'-signer.txt')).read_text())[1]
    r={'run':int(os.environ['GITHUB_RUN_ID']),'source':os.environ['GITHUB_SHA'],'deviceApi':34,'packages':{M:{'apk':'1989-File-Desk.apk','signer':signer('manager')},R:{'apk':'Lantern-Room.apk','signer':signer('reader')}},'stockInstalled':False,'regularManagerInstalled':False,'delivery':'User selected the active JSON in Android Files from the separate File Desk test manager. Lantern Room has no ROTO metadata or manager integration.',
       'conditions':[{'sample':f,'subtitle':s,'correctOrderTested':seq} for f,s,seq in [('off.png',None,default),('on.png','Legacy: Granny',changed),('off-again.png',None,default),(None,'Midnight Bell',variant)]],
       'firstOfferReadOpens':counted,'oldUriDidNotOpenReplacement':True,'persistedGrantAfterColdStart':True,'invalidPackRefused':True,'invalidCardKeptPrevious':True,'manualForgetRestoredDefault':True,'secondPackSha256':digest(D/'Second-Card.roto'), 'sha256':{p.name:digest(p) for p in sorted(OUT.iterdir()) if p.suffix in ('.png','.apk','.roto')}}
    (OUT/'device.json').write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)
if __name__=='__main__':
    try:run()
    except Exception as e:
        pid=shell('pidof',M).decode().strip() if M in shell('ps','-A').decode() else ''
        if pid.isdigit():
            log=adb('logcat','-d','--pid='+pid,'-s','FileDeskLab:I','*:S').decode(errors='replace');print('::notice title=Own provider events::'+', '.join(re.findall(r'FileDeskLab: (list-roots|root-info|file-info|list-one|list-empty|open-read)',log)[-30:]),flush=True)
        where=' > '.join(f'{v.name}:{v.lineno}' for v in traceback.extract_tb(e.__traceback__)[-5:]);print('::error title=Picker lab device::'+(where+': '+str(e)).replace('%','%25').replace('\n','%0A')[:3500],flush=True);raise
