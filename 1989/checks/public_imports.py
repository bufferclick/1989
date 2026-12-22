"""Read declared platform import interfaces from the exact stock release; never modify or install it."""
import argparse
import json
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from stock_info import sha256

STOCK = '1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c'
ANDROID = '{http://schemas.android.com/apk/res/android}'

def inspect(apk, sdk):
    if sha256(apk) != STOCK: raise ValueError('Not the pinned Mobile 1.3.3 release')
    tool = shutil.which('apkanalyzer') or next(iter(sorted((sdk/'cmdline-tools').glob('*/bin/apkanalyzer'))), None)
    if not tool: raise ValueError('Android SDK apkanalyzer is required')
    out = subprocess.check_output([tool, 'manifest', 'print', apk], timeout=90)
    root = ET.fromstring(out); app = root.find('application'); assert app is not None
    advertised = []; docs = []; launcher = []
    for node in app:
        for surface in node.findall('intent-filter'):
            actions = sorted(n.get(ANDROID+'name','') for n in surface.findall('action'))
            categories = sorted(n.get(ANDROID+'name','') for n in surface.findall('category'))
            if node.get(ANDROID+'exported','true') != 'true': continue
            if node.tag == 'provider' and 'android.content.action.DOCUMENTS_PROVIDER' in actions:
                docs.append(node.get(ANDROID+'name'))
            if node.tag not in ('activity','activity-alias'): continue
            if 'android.intent.action.MAIN' in actions and 'android.intent.category.LAUNCHER' in categories:
                launcher.append(node.get(ANDROID+'name'))
            if any(n.rsplit('.',1)[-1] in {'VIEW','SEND','SEND_MULTIPLE','EDIT','GET_CONTENT','OPEN_DOCUMENT','OPEN_DOCUMENT_TREE','CREATE_DOCUMENT'} for n in actions) or 'android.intent.category.BROWSABLE' in categories:
                advertised.append({'activity':node.get(ANDROID+'name'), 'actions':actions,'categories':categories,'data':[{k.removeprefix(ANDROID):v for k,v in n.attrib.items()} for n in surface.findall('data')]})
    with zipfile.ZipFile(apk) as z:
        assets = [n for n in z.namelist() if n.startswith('assets/') and not n.endswith('/')]
        hints = [n for n in assets if re.search(r'(?:^|/)(?:mods?|modding|overlays?|mod[-_.]?(?:api|sdk|manifest|guide|readme))(?:/|\.|$)|\.(?:roto|modmanifest)$',n,re.I)]
        packages = [n for n in assets if n.lower().endswith('.roto')]
    aapt = sdk/'build-tools/35.0.0/aapt2'
    groups = subprocess.run([aapt,'dump','overlayable',apk],capture_output=True,text=True,timeout=60,check=True).stdout.strip().splitlines()
    resources = subprocess.check_output([aapt,'dump','resources','--no-values',apk],text=True,timeout=60)
    # Android resource names (not Unity scene contents). A platform overlay can't introduce a Unity menu element.
    named = sorted(set(re.findall(r'\b(?:string|layout|drawable)/[\w.]*subtitle[\w.]*',resources,re.I)))
    return {'apkSHA256':STOCK,'package':root.get('package'), 'launcher':launcher, 'externalDocumentOrDeepLinkActivities':advertised,
            'documentsProviders':docs, 'androidOverlayableReport':groups[:25],'androidOverlayableReportLines':len(groups),
            'androidResourceNamesContainingSubtitle':named[:25], 'assetEntries':len(assets), 'looseModPathCandidates':hints[:25],
            'looseModPathCandidateCount':len(hints), 'bundledRotoCount':len(packages)}

if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('apk',type=Path);args=ap.parse_args()
    data=inspect(args.apk,Path(os.environ['ANDROID_HOME']));print(json.dumps(data,indent=2))
    if os.environ.get('GITHUB_ACTIONS')=='true':
        # Small public metadata only; don't silently truncate a result and report it as absence.
        msg=json.dumps(data,separators=(',',':')).replace('%','%25');assert len(msg)<6000
        print('::notice title=Public import inventory::'+msg)
