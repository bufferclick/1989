"""Look for a player-facing *worked input contract* in named TextAsset guides.
Scope: the same pinned ordinary Unity data, including resources.assets if present.
Read a text body only for a small positive allowlist of guide names. Never interpret
code/configs, follow URLs or output packaged media, an entire manual, or game scripts.
"""
import collections
import re
from plain_scenes import banks
from text_labels import SENSITIVE, clean
from widget_map import prefix_bytes

BANKS=re.compile(r'(?:globalgamemanagers|resources|sharedassets[0-7])\.assets|level[0-7]')
SUBJECT=r'(?:player|mod(?:ding)?|custom(?:music|chase(?:music)?|content|tracks?)|music|subtitle|locali[sz]ation|translation|level|map|layout|import|pack)'
DOC=r'(?:readme|help|guides?|manual|instructions?|tutorial|howto)'
GUIDE=re.compile(rf'(?:{DOC}(?:{SUBJECT})?|{SUBJECT}{DOC}|howto(?:play|import|loadpacks)|custommusicinstructions)',re.I)
HINT=re.compile(r'\.(?:wav|ogg|mp3|roto|json|txt)\b|\b(?:subtitle|translation|import|export|folder|directory|files?|file picker|mods|custom (?:content|music))\b',re.I)


def guide_name(name):
    if not re.fullmatch(r'[\w ._-]{1,96}',name) or SENSITIVE.search(name):return False
    stem=re.sub(r'\.(?:md|txt)$','',name,flags=re.I)
    return bool(GUIDE.fullmatch(re.sub(r'[-_ ]','',stem)))


def read_guide(data, off):
    if off+4>len(data):return None
    n=int.from_bytes(data[off:off+4],'little');end=off+4+n
    if not 0<n<=48*1024 or end>len(data) or len(data)-end>3 or any(data[end:]):return None
    try:s=data[off+4:end].decode('utf-8-sig')
    except UnicodeError:return None
    if not all(c.isprintable() or c in '\n\r\t' for c in s):return None
    if re.search(r'<script|using UnityEngine|class [A-Za-z]+\s*[:{]|^\s*[\[{]',s,re.I):return None
    # Only short, relevant human-readable lines. Skip URLs/credentials wholesale.
    lines=[clean(line) for line in s.splitlines() if len(line)<=400 and HINT.search(line) and not SENSITIVE.search(line)]
    return list(dict.fromkeys(line for line in lines if line))[:6]


def audit(apk):
    from UnityPy import Environment
    from UnityPy.streams import EndianBinaryReader
    from UnityPy.files.SerializedFile import SerializedFile
    data,scope=banks(apk,BANKS);counts=collections.Counter();rows=[];env=Environment()
    while data:
        bank,chunk=data.popitem();sf=SerializedFile(EndianBinaryReader(chunk),parent=env,name=bank)
        if sf.header.endian!='<':continue
        counts[bank]=0
        for obj in sf.objects.values():
            if obj.type.name!='TextAsset':continue
            counts[bank]+=1
            head=prefix_bytes(obj,112);n=int.from_bytes(head[:4],'little')
            if not 0<n<=96 or len(head)<4+n:continue
            try:name=head[4:4+n].decode('utf-8')
            except UnicodeError:continue
            if not guide_name(name):continue
            row={'bank':bank,'name':name,'bodyInspected':False};rows.append(row)
            if obj.byte_size>50*1024:continue
            lines=read_guide(prefix_bytes(obj,obj.byte_size),(4+n+3)&~3)
            if lines is not None:row.update(bodyInspected=True,inputWording=lines)
    return {'archive':scope,'textAssetCounts':dict(sorted(counts.items())),'guideCandidates':rows,
            'scope':'Named, small, plain player help documents in selected scene/asset banks. No arbitrary string search. Not an exhaustive search of dynamic content or external documentation.'}
