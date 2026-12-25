"""Export ONLY a rest-rig descriptor from the exact Mobile 1.3.3 stock input.
No geometry, weights, textures, clips, game code or game package is exported or changed.
Requires Python 3.11+ and UnityPy 1.25.4. `build_skin.py` sits next to this file.
"""
import argparse,hashlib,json,math,struct,zipfile
from pathlib import Path

SIZE=301250979
STOCK='1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c'
LIVE='Entities/Granny-Stuff/GrannyParent/GrannyTest6/Granny'


def inverse(a):
    m=[[a[4*c+r] for c in range(4)]+[float(c==r) for c in range(4)] for r in range(4)]
    for c in range(4):
        k=max(range(c,4),key=lambda r:abs(m[r][c]));m[c],m[k]=m[k],m[c];v=m[c][c]
        if abs(v)<1e-9:raise ValueError('Singular bind matrix')
        m[c]=[x/v for x in m[c]]
        for r in range(4):
            if r!=c:
                v=m[r][c];m[r]=[x-v*y for x,y in zip(m[r],m[c])]
    return [m[r][c+4] for c in range(4) for r in range(4)]


def inspect(apk):
    import UnityPy
    from build_skin import IDENTITY,times,rig
    with apk.open('rb') as src:
        if apk.stat().st_size!=SIZE or hashlib.file_digest(src,'sha256').hexdigest()!=STOCK:raise ValueError('Not the pinned stock Mobile 1.3.3 release')
        with zipfile.ZipFile(src) as z:env=UnityPy.load(z.read('assets/bin/Data/data.unity3d'))
    scene,=[s for s in env.assets if s.name=='level1'];objects=scene.objects;names={o.path_id:o.peek_name() for o in objects.values() if o.type.name=='GameObject'};tr={};go={}
    for o in objects.values():
        if o.type.name not in ('Transform','RectTransform'):continue
        v=o.read();parent=v.m_Father.m_PathID;g=v.m_GameObject.m_PathID;tr[o.path_id]=(names[g],parent);go[g]=o.path_id
    def path(i):
        rows=[]
        while i and len(rows)<80:
            name,i=tr[i];rows.append(name)
        if i:raise ValueError('Unexpected hierarchy depth')
        return '/'.join(rows[::-1])
    targets=[]
    for o in objects.values():
        if o.type.name=='SkinnedMeshRenderer':
            row=o.read_typetree();key=row['m_GameObject']['m_PathID']
            if path(go[key])==LIVE:targets.append(row)
    renderer,=targets;ref=renderer['m_Mesh'];name=scene.externals[ref['m_FileID']-1].path.rsplit('/',1)[-1];bank,=[s for s in env.assets if s.name==name];m=bank.objects[ref['m_PathID']].read_typetree()
    ds=renderer['m_Bones'];ids=[d['m_PathID'] for d in ds];poses=m['m_BindPose']
    if len(ids)!=39 or len(set(ids))!=39 or len(poses)!=len(ids) or any(d['m_FileID']!=0 for d in ds):raise ValueError('Unexpected live renderer rig')
    # Read by named row/column, write glTF column-major while changing handedness.
    bind=[[v['e%d%d'%(r,c)]*(-1 if (c==2)!=(r==2) else 1) for c in range(4) for r in range(4)] for v in poses];bones=[]
    for i,ident in enumerate(ids):
        n,parent=tr[ident];seen=set()
        while parent and parent not in ids:
            if parent in seen:raise ValueError('Cycle in skeleton')
            seen.add(parent);_,parent=tr[parent]
        p=ids.index(parent) if parent else -1;local=times(bind[p] if p>=0 else IDENTITY,inverse(bind[i]));bones.append(dict(name=n,parent=p,local=local,inverseBind=bind[i]))
    data=dict(format='1989.skin-rig/1',bones=bones);rig(data)
    vertex=m['m_VertexData'];packed=m['m_CompressedMesh'];info=dict(path=LIVE,bank=name,mesh=ref,vertices=vertex['m_VertexCount'],submeshes=[{k:s[k] for k in ('indexCount','topology','vertexCount')} for s in m['m_SubMeshes']],indexFormat=m['m_IndexFormat'],compression=m['m_MeshCompression'],streamBytes=m['m_StreamData']['size'],inlineBytes=len(vertex['m_DataSize']),channels=vertex['m_Channels'],packedCounts={k:v['m_NumItems'] for k,v in packed.items() if isinstance(v,dict) and 'm_NumItems' in v},bones=len(bones),materialCount=len(renderer['m_Materials']))
    return data,info

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('apk',type=Path);p.add_argument('out',type=Path);a=p.parse_args();doc,info=inspect(a.apk)
    with a.out.open('x',encoding='utf8') as f:json.dump(doc,f,ensure_ascii=False,indent=1,allow_nan=False);f.write('\n')
    print('Rig metadata: '+json.dumps(info,separators=(',',':')))
