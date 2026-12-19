"""Collect only the title/secondary-menu scene layout and asset names for the port."""
import base64
from collections import defaultdict
import gzip
import json
from pathlib import Path
import struct
import sys
import zipfile
import UnityPy

out = Path(sys.argv[2]); out.mkdir(exist_ok=True, parents=True)
archive = zipfile.ZipFile(sys.argv[1]); prefix = 'granny-legacy-rust-v1.0.3/Granny Legacy_Data/'
def load(name):
    return next(iter(UnityPy.load(archive.read(prefix+name)).files.values()))
def save(name, obj):
    (out/name).write_bytes(gzip.compress(json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
resources = {}; named={}
for name in ['globalgamemanagers.assets','sharedassets0.assets','sharedassets2.assets','resources.assets','Resources/unity_builtin_extra','Resources/unity default resources']:
    file=load(name)
    ids={}
    for obj in file.objects.values():
        if obj.type.name in ('AudioClip','MonoScript','Texture2D','Sprite','Font','TextAsset','Mesh','Material','VideoClip','MonoBehaviour'):
            try: ids[obj.path_id]=[obj.type.name,obj.peek_name()]
            except (ValueError,AttributeError): pass
    resources[name.split('/')[-1]]=ids
save('resources.json.gz',resources)
for name in ['level0','level2']:
    file=load(name); ext=['']+[x.path.split('/')[-1] for x in file.externals]; items={}; transforms={}; children=defaultdict(list)
    for obj in file.objects.values():
        t=obj.type.name
        if t not in ('GameObject','Transform','RectTransform'):continue
        d=obj.read()
        if t=='GameObject':items[obj.path_id]={'n':d.m_Name,'on':bool(d.m_IsActive)}
        else:
            transforms[obj.path_id]=d;children[d.m_Father.m_PathID].append(obj.path_id)
    def vec(a):return [round(a.x,5),round(a.y,5)]
    for i,d in transforms.items():
        row=items[d.m_GameObject.m_PathID]; row['p']=transforms[d.m_Father.m_PathID].m_GameObject.m_PathID if d.m_Father.m_PathID else 0
        row['c']=[transforms[x.m_PathID].m_GameObject.m_PathID for x in d.m_Children]; row['s']=vec(d.m_LocalScale)
        if hasattr(d,'m_AnchorMin'):
            row['r']=[*vec(d.m_AnchorMin),*vec(d.m_AnchorMax),*vec(d.m_AnchoredPosition),*vec(d.m_SizeDelta),*vec(d.m_Pivot)];row['z']=round(d.m_LocalRotation.z,5)
    for obj in file.objects.values():
        if obj.type.name=='MonoBehaviour':
            raw=obj.get_raw_data(); go=struct.unpack_from('<q',raw,4)[0];sc,idx=struct.unpack_from('<iq',raw,16); cls=resources.get(ext[sc],{}).get(idx,[None,str(idx)])[1];
            if go not in items:continue
            items[go].setdefault('m',[]).append([cls,base64.b64encode(raw[32:]).decode()]);
    save(name+'.json.gz',{'externals':ext,'nodes':items})
