"""Identify ordinary data containers and loose player guides in the one pinned release. Read-only."""
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'checks'))
from stock_info import LISTED_BYTES, sha256

STOCK = '1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c'
GUIDE = re.compile(r'(?:readme|how[-_ ]?to|player[-_ ]?guide|modding|custom[-_ ]?(?:music|tracks|content)|instructions)(?:[._ -].*)?\.(?:md|txt|html|json)$', re.I)

def stock_zip(apk):
    if apk.stat().st_size != LISTED_BYTES or sha256(apk) != STOCK:
        raise ValueError('Not the pinned stock 1.3.3 release')
    return zipfile.ZipFile(apk)

def inventory(apk):
    containers=[]; guides=[]; asset_count=0; standalone_scenes=0
    with stock_zip(apk) as z:
        for entry in z.infolist():
            n=entry.filename
            if not n.startswith('assets/') or entry.is_dir():continue
            asset_count+=1
            if entry.flag_bits & 1:continue
            path=Path(n)
            if GUIDE.fullmatch(path.name) and entry.file_size<=64*1024:guides.append(n)
            if re.fullmatch(r'assets/bin/Data/level\d+',n):standalone_scenes+=1
            # Only a conventional Unity asset bundle, never load DEX, libraries or executable metadata.
            if n != 'assets/bin/Data/data.unity3d':continue
            with z.open(entry) as f: header=f.read(192)
            row={'entry':n, 'bytes':entry.file_size, 'standardUnityFS':header.startswith(b'UnityFS\0')}
            if row['standardUnityFS']:
                version=struct.unpack_from('>I',header,8)[0]; gen,rev,rest=header[12:].split(b'\0',2)
                if not re.fullmatch(rb'[0-9.a-zA-Z_-]{1,40}',gen) or not re.fullmatch(rb'[0-9.a-zA-Z_-]{1,40}',rev):raise ValueError('Unsupported header')
                size,packed,raw,flags=struct.unpack_from('>QIII',rest)
                row.update(format=version,revision=rev.decode(),sizeMatches=size==entry.file_size,directoryPacked=packed,directoryRaw=raw,flags=flags)
            containers.append(row)
    return {'stockSha256':STOCK,'assets':asset_count,'smallLooseGuideCandidates':guides,'standaloneLevels':standalone_scenes,'containers':containers,
            'scope':'APK asset entry names and conventional bundle header only. No code, track, game save or runtime inspection.'}
