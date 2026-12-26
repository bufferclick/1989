"""One bounded stock interoperability question: is there a player-file entry point for the title/audio?
Static candidates are not reachability or file consumption. Emit no APK, library or raw string dump.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from public_assets import STOCK, stock_zip
from stock_info import inspect,sha256
from markers import ACTIONS,Unsupported,dex,literal_table
import title_bindings

CONTROL='a2f6765018dec353641996322712d4c9b7b497d424de66ab2573f9fdcde7c828'
PACKAGE='com.OmegaMegaGigalIntel.GrannyLegacy'
SIGNER='d3c47cabef7a88f5f80298d37e3579acc91aeb7b96755263cc21602e70d12211'
ANDROID='{http://schemas.android.com/apk/res/android}'
PERMS={'READ_EXTERNAL_STORAGE','WRITE_EXTERNAL_STORAGE','MANAGE_EXTERNAL_STORAGE','READ_MEDIA_AUDIO','READ_MEDIA_IMAGES','READ_MEDIA_VIDEO','READ_MEDIA_VISUAL_USER_SELECTED'}
META='assets/bin/Data/Managed/Metadata/global-metadata.dat'


def member(z, e, limit):
    if e.flag_bits & 1 or e.compress_type not in (0,8) or not 0 < e.file_size <= limit:
        raise Unsupported('Not an eligible plain member')
    with z.open(e) as f: data=f.read(limit+1)
    if len(data)!=e.file_size:raise Unsupported('Wrong member size')
    return data


def tables(z):
    names=sorted(e.filename for e in z.infolist() if re.fullmatch(r'classes(?:[2-9]|[1-9][0-9]+)?\.dex',e.filename))
    if len(names)>16 or len(set(names))!=len(names):raise Unsupported('Unexpected DEX set')
    result={}
    for name in names:
        try: result[name]={'status':'inspected',**dex(member(z,z.getinfo(name),64<<20))}
        except Unsupported as e:result[name]={'status':'unsupported','reason':str(e)}
    return result


def manifest(tool, apk):
    raw=subprocess.check_output([tool,'manifest','print',apk],timeout=90)
    root=ET.fromstring(raw);app=root.find('application');sdk=root.find('uses-sdk')
    if root.get('package')!=PACKAGE or app is None or sdk is None:raise ValueError('Unexpected manifest')
    perms=[]
    for node in root:
        if node.tag not in ('uses-permission','uses-permission-sdk-23'):continue
        name=node.get(ANDROID+'name','').removeprefix('android.permission.')
        if name in PERMS:perms.append({'name':name,'maxSdkVersion':node.get(ANDROID+'maxSdkVersion'),'element':node.tag})
    query=sorted({node.get(ANDROID+'name') for node in root.findall('./queries/intent/action') if node.get(ANDROID+'name') in ACTIONS})
    return {'targetSdk':sdk.get(ANDROID+'targetSdkVersion'),'storagePermissionRequests':perms,'requestLegacyExternalStorage':app.get(ANDROID+'requestLegacyExternalStorage'),
            'pickerActionsInVisibilityQueries':query, 'limit':'A permission or package-visibility query is neither a file read nor a requirement for launching Android Files.'}


def run(apk,control,sdk):
    build=sdk/'build-tools/35.0.0'; info=inspect(build/'aapt',build/'apksigner',apk)
    if (info['package'],info['versionName'],info['versionCode'],info['sha256'],info['signerSha256'])!=(PACKAGE,'1.3.3',1,STOCK,[SIGNER]):raise ValueError('Unexpected stock identity')
    if sha256(control)!=CONTROL:raise ValueError('Wrong Files picker control')
    with zipfile.ZipFile(control) as z:positive=tables(z)
    if not any('android.intent.action.OPEN_DOCUMENT' in r.get('picker',[]) for r in positive.values()):raise ValueError('Known real Files client not detected')
    with stock_zip(apk) as z:
        java=tables(z); entries=[e for e in z.infolist() if e.filename==META]
        if not entries:managed={'status':'not present at standard loose location'}
        elif len(entries)!=1:raise ValueError('Unexpected metadata entry count')
        else:
            try:managed={'status':'inspected',**literal_table(member(z,entries[0],64<<20))}
            except Unsupported as e:managed={'status':'unsupported','reason':str(e)}
    analyzer=shutil.which('apkanalyzer') or next(iter(sorted((sdk/'cmdline-tools').glob('*/bin/apkanalyzer'))),None)
    if not analyzer:raise ValueError('Android SDK apkanalyzer required')
    return {'experiment':'ingress','run':int(os.environ['GITHUB_RUN_ID']),'source':os.environ['GITHUB_SHA'],'stockSha256':STOCK,'game':info,
            'knownPickerClient':{'apk':'1989.26.7.apk','sha256':CONTROL,'dex':positive},'manifest':manifest(analyzer,apk),
            'stockDex':java,'stockManagedLiterals':managed,'titleBindings':title_bindings.inspect(apk),
            'limit':'Static indicators only. Dynamic construction, native implementations, other packages and external publisher instructions are not ruled out. No installation of third-party builds, private state, code disassembly or modifications.'}

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('stock',type=Path);cli.add_argument('control',type=Path);cli.add_argument('out',type=Path)
    args=cli.parse_args();report=run(args.stock,args.control,Path(os.environ['ANDROID_HOME']))
    with args.out.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write('\n')
