"""Inspect serialized scene resources in the PC release (never run its binaries)."""
from collections import Counter
from pathlib import PurePosixPath
import json
import re
import sys
import zipfile
import UnityPy


def note(title, lines):
    text = '\n'.join(map(str, lines))
    print('::notice title=' + title + '::' + text.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A'))


def pages(title, rows):
    batch = []
    for row in rows:
        batch.append(row)
        if sum(map(len,batch)) > 18000:
            note(title,batch)
            batch = []
    if batch: note(title,batch)


with zipfile.ZipFile(sys.argv[1]) as archive:
    note('Sizes', [f'{f.filename} {f.file_size}' for f in archive.infolist()])
    for f in archive.infolist():
        name = PurePosixPath(f.filename).name
        if name not in ('level0','level1','level2','sharedassets0.assets','sharedassets1.assets','sharedassets2.assets','resources.assets','globalgamemanagers.assets'): continue
        env = UnityPy.load(archive.read(f))
        note(name+' types', Counter(o.type.name for o in env.objects).most_common(100))
        if name.startswith('level'):
            objs = {}; trans = {}; scripts = {}
            for o in env.objects:
                if o.type.name == 'GameObject':
                    d = o.read(); objs[o.path_id] = d.m_Name
                elif o.type.name in ['Transform','RectTransform']:
                    d = o.read(); trans[o.path_id] = (d.m_GameObject.m_PathID,d.m_Father.m_PathID)
            def path(i):
                go, parent = trans[i]
                return (path(parent)+'/' if parent in trans else '')+objs[go]
            roots = [path(i) for i,(_,p) in trans.items() if p not in trans]
            pages(name+' roots',roots[:150]); pages(name+' UI', [path(i) for i in trans if any(x in path(i).lower() for x in ['canvas','mainmenu','/shop','achievement','settings'])][:3500] if name!='level1' else [])
            pages(name+' samples',[path(i) for i in list(trans)[:50]])
        else:
            rows=[]
            for o in env.objects:
                if o.type.name not in ['Sprite','Texture2D','TextAsset','AudioClip','Font','VideoClip','MonoScript']: continue
                if name=='sharedassets1.assets' and o.type.name not in ['TextAsset','Font']: continue
                try: rows.append(f'{o.type.name} {o.path_id} {o.peek_name()}')
                except Exception: continue
            pages(name+' resources',rows)
