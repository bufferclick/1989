#!/usr/bin/env python3
"""Record a manual, unmodified-game control/treatment/control test on a disposable Android device.

Requires adb, the manager APK, the original game APK, and a person operating the device.
Never patches APKs, reads private data or judges a Unity menu using accessibility text alone.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import struct
import time
from pathlib import Path

MANAGER = 'app.buffer.n1989'
MOD = Path(__file__).resolve().parents[1] / 'mods/Legacy-Granny.roto'
GAME_PAGE = 'https://gamejolt.com/games/grannylegacy/1011593'
OFFICIAL_FILE = 'granny-legacy-v1.3.3.apk'
LISTED_BYTES = 301250979

def sha256(file):
    h = hashlib.sha256()
    with file.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''): h.update(chunk)
    return h.hexdigest()

def inspect(aapt, tool, file):
    subprocess.run([tool,'verify',str(file)], check=True, stdout=subprocess.DEVNULL)
    text = subprocess.check_output([aapt, 'dump', 'badging', str(file)], text=True, errors='replace')
    fields = re.search(r"^package: name='([^']+)' versionCode='(\d+)' versionName='([^']*)'",text,re.M)
    if not fields or not re.fullmatch(r'[A-Za-z][\w]*(?:\.[A-Za-z][\w]*)+',fields[1]): raise ValueError('No valid Android package record')
    abi = re.search(r'^native-code:\s*(.*)$',text,re.M)
    tree = subprocess.check_output([aapt, 'dump', 'xmltree', str(file), 'AndroidManifest.xml'], text=True, errors='replace')
    return dict(package=fields[1],versionCode=int(fields[2]),versionName=fields[3],bytes=file.stat().st_size,sha256=sha256(file),
                packagedAbis=re.findall(r"'([^']+)'",abi[1]) if abi else [],rotoMetadataNamePresent='"app.buffer.n1989.ROTO_API"' in tree)

def run(args):
    data = {k:inspect(args.aapt,args.apksigner,f) for k,f in [('game',args.game),('manager',args.manager)]}
    pkg=data['game']['package']
    if data['manager']['package'] != MANAGER:raise ValueError('Manager input has the wrong package name')
    if pkg==MANAGER or pkg.startswith(MANAGER+'.'): raise ValueError('The game input is a manager or test fixture, not a stock-game test')
    data.update(sourcePage=GAME_PAGE, sourceListing={'file':OFFICIAL_FILE,'version':'1.3.3','bytes':LISTED_BYTES},modSha256=sha256(MOD))
    print(json.dumps(data,indent=2));print('Compare the game input with OmGi’s download yourself. Filename and byte count alone cannot authenticate a publisher.')
    if not sys.stdin.isatty(): raise RuntimeError('Interactive confirmation and access to the device display are required.')
    if input('Type RECORD to use the named disposable device (do not use a personal profile): ')!='RECORD':return
    # Never overwrite a game, uninstall an existing manager or downgrade an existing installation.
    adb=[args.adb,'-s',args.serial]
    def call(*params): return subprocess.check_output([*adb,*params],timeout=210).decode(errors='replace').strip()
    def current():
        window=call('shell','dumpsys','window','windows'); focus=re.search(r'mCurrentFocus=Window\{[^\n]+? ([\w.]+)/',window)
        if not focus:
            window=call('shell','dumpsys','activity','activities'); focus=re.search(r'(?:mResumedActivity|topResumedActivity)[^\n]+? ([\w.]+)/',window)
        if not focus: raise ValueError('Android did not identify the foreground app')
        return focus[1]
    if call('get-state')!='device':raise ValueError('Device unavailable')
    data['deviceApi']=call('shell','getprop','ro.build.version.sdk');data['deviceAbis']=call('shell','getprop','ro.product.cpu.abilist')
    print('Device ABIs:',data['deviceAbis'],'/ APK ABIs:',data['game']['packagedAbis'])
    installed=set(call('shell','pm','list','packages').splitlines())
    if any('package:'+p in installed for p in (MANAGER,pkg)):raise ValueError('Use a fresh disposable device. One of the packages is already installed.')
    args.output.mkdir(parents=True,exist_ok=False)
    def save(): (args.output/'session.json').write_text(json.dumps(data,indent=2)+'\n')
    data['conditions']=[];save()
    for f in [args.game,args.manager]:print(call('install',str(f)))
    src='/sdcard/Download/Legacy-Granny.roto';call('shell','mkdir','-p','/sdcard/Download');call('push',str(MOD),src)
    call('shell','am','broadcast','-a','android.intent.action.MEDIA_SCANNER_SCAN_FILE','-d','file://'+src)
    call('shell','am','start','-W','-n',MANAGER+'/.Desk')
    print('In Setup confirm the actual game. Import only Legacy-Granny.roto in Library. Leave all other mods disabled.')
    for number,(label,instruction) in enumerate([('control','Disable Legacy: Granny'),('enabled','Enable Legacy: Granny'),('disabled','Disable Legacy: Granny again')],1):
        call('shell','am','force-stop',pkg);call('shell','am','start','-W','-n',MANAGER+'/.Desk')
        input(instruction+'. Stay in the manager Library; press Enter here when ready.')
        if current()!=MANAGER:raise ValueError('The manager must be in the foreground before capturing the library')
        prefix=f'{number}-{label}'
        def screenshot(suffix):
            data=subprocess.check_output([*adb,'exec-out','screencap','-p'],timeout=20)
            if data[:8] != b'\x89PNG\r\n\x1a\n' or min(struct.unpack('>II',data[16:24])) < 240:raise ValueError('No valid screen capture')
            (args.output/(prefix+'-'+suffix+'.png')).write_bytes(data)
        screenshot('library'); clip=f'/sdcard/Download/1989-check-{time.time_ns()}.mp4'
        running=subprocess.run([*adb,'shell','pidof','screenrecord'],capture_output=True)
        if running.stdout.strip():raise ValueError('Another screen recording is already running')
        proc=subprocess.Popen([*adb,'shell','screenrecord','--time-limit','180',clip],stdout=subprocess.DEVNULL)
        try:
            input('Recording. Tap Launch with mods. Navigate to the actual main menu, dismiss pop-ups, then press Enter here.')
            if proc.poll() is not None:raise ValueError('Recording ended before reaching the menu')
            if current()!=pkg:raise ValueError('The original game package is not in front; not counting this capture')
            screenshot('menu')
            observation=input('Do you see the additional line “Legacy: Granny” below “Granny Legacy”? [yes/no/inconclusive] ').strip().lower()
            if observation not in {'yes','no','inconclusive'}:observation='inconclusive'
        finally:
            if proc.poll() is None:
                # This is a disposable, single-operator device with one screen recorder.
                for pid in call('shell','pidof','screenrecord').split():
                    if pid.isdigit(): call('shell','kill','-2',pid)
                proc.wait(timeout=12)
        local=args.output/(prefix+'.mp4');call('pull',clip,str(local));call('shell','rm','-f',clip)
        with local.open('rb') as stream:
            if b'ftyp' not in stream.read(64) or local.stat().st_size<8192:raise ValueError('No complete recording; check the device recorder')
        data['conditions'].append(dict(condition=label,foreground=pkg,operatorObservedSubtitle=observation));save()
    observed=[r['operatorObservedSubtitle'] for r in data['conditions']]
    data['result']='Visible only with mod enabled (operator observation; review recordings).' if observed==['no','yes','no'] else 'Not demonstrated in the stock game by this run.'
    save();print(data['result']);print('Review and redact the recordings before sharing. The game APK is not included in the output.')

if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    for name in ('game','manager','output'):cmd.add_argument('--'+name,type=Path,required=True)
    cmd.add_argument('--serial',required=True,help='Explicit adb serial of a fresh device or emulator')
    for name in ('adb','aapt','apksigner'):cmd.add_argument('--'+name,default=shutil.which(name) or name)
    run(cmd.parse_args())
