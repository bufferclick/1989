"""Prepare a local character for TEXTURES. Optionally preview an in-place motion
on its own skeleton. This is an offline art tool, not a player animation loader.
Use existing GLB files, or pass a local FBX2glTF executable for FBX inputs.
"""
import argparse
import copy
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile


def require(condition, why):
    if not condition: raise ValueError(why)


def load(path, converter, folder):
    if path.suffix.lower()=='.fbx':
        require(converter is not None,'For FBX, supply --fbx-tool or export a GLB from Blender.')
        out=folder/(path.stem+'.glb')
        subprocess.run([str(converter.resolve()),'--binary','--input',str(path.resolve()),'--output',str(out)],check=True,timeout=180)
        path=out
    require(path.suffix.lower()=='.glb' and 28<=path.stat().st_size<=256<<20,'Choose a self-contained GLB 2.0 (desktop tool limit 256 MiB).')
    raw=path.read_bytes();magic,version,size,n,kind=struct.unpack_from('<4sIIII',raw)
    require((magic,version,size,kind)==(b'glTF',2,len(raw),0x4e4f534a) and n%4==0 and n<=len(raw)-28,'Incomplete or invalid JSON chunk.')
    doc=json.loads(raw[20:20+n]);m,kind=struct.unpack_from('<II',raw,20+n)
    require(kind==0x004e4942 and 28+n+m==len(raw) and m%4==0,'Incomplete binary chunk.')
    buf,=doc['buffers'];length=buf['byteLength'];require('uri' not in buf and 0<=m-length<4 and all('uri' not in i for i in doc.get('images',[])),'Embed buffers and images in one GLB.')
    return doc,raw[28+n:28+n+length]


def encoded(doc, data):
    text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode();text+=b' '*(-len(text)%4);data+=b'\0'*(-len(data)%4)
    return struct.pack('<4sIIII',b'glTF',2,28+len(text)+len(data),len(text),0x4e4f534a)+text+struct.pack('<II',len(data),0x004e4942)+data


def role(name):
    """Anatomical aliases, not filenames or fixed joint indices."""
    n=re.sub(r'^(?:mixamorig\d*[:_]?|bip0*1[ _.-]*)','',name.lower().split('|')[-1]);n=re.sub(r'^.*:','',n)
    side='';m=re.match(r'^(left|right|[lr][ _.\-])(.+)',n)
    if m:side=m[1][0];n=m[2]
    elif re.search(r'[_.][lr]$',n):side=n[-1];n=n[:-2]
    n=re.sub('[ _.-]','',n)
    if side:
        limb={'shoulder':'clavicle','arm':'upperarm','lowerarm':'forearm','upperleg':'thigh','upleg':'thigh','lowerleg':'calf','leg':'calf','shin':'calf','wrist':'hand','ankle':'foot'}.get(n,n)
        return side+limb if limb in ('clavicle','upperarm','forearm','hand','thigh','calf','foot','toe','toebase') else None
    return {'hips':'hips','pelvis':'hips','spine':'spine','spine1':'chest','chest':'chest','spine2':'upperchest','upperchest':'upperchest','head':'head','neck':'neck'}.get(n)


def skeleton(doc):
    import numpy as np
    from scipy.spatial.transform import Rotation as R
    nodes=doc['nodes'];require(0<len(nodes)<=1024,'Expected one character scene.');parents={};local=[];rot=[];roles={}
    for i,n in enumerate(nodes):
        key=role(n.get('name',''))
        if key:
            require(key not in roles,'Ambiguous anatomical joint: '+key);roles[key]=i
        for child in n.get('children',[]):
            require(isinstance(child,int) and 0<=child<len(nodes) and child not in parents,'Invalid skeleton hierarchy.');parents[child]=i
        if 'matrix' in n:
            base=np.array(n['matrix'],dtype=float).reshape(4,4).T;axes=base[:3,:3];mat=axes/np.linalg.norm(axes,axis=0)
            require(np.allclose(mat.T@mat,np.eye(3),atol=1e-5) and np.linalg.det(mat)>0,'Apply sheared or mirrored armature transforms before export.');q=R.from_matrix(mat)
        else:
            q=R.from_quat(n.get('rotation',[0,0,0,1]));base=np.eye(4);base[:3,:3]=q.as_matrix()@np.diag(n.get('scale',[1,1,1]));base[:3,3]=n.get('translation',[0,0,0])
        require(np.isfinite(base).all(),'Invalid rest transform.');rot.append(q);local.append(base)
    order=[];todo=[i for i in range(len(nodes)) if i not in parents];world={};rest={}
    while todo:
        i=todo.pop();order.append(i);p=parents.get(i);world[i]=local[i] if p is None else world[p]@local[i];rest[i]=rot[i] if p is None else rest[p]*rot[i];todo.extend(nodes[i].get('children',[]))
    require(len(order)==len(nodes),'Cyclic skeleton.');require({'lupperarm','rupperarm','head'}<=roles.keys() and ('hips' in roles or 'spine' in roles),'Expected a humanoid armature; auto-rig a static mesh first.')
    pos=lambda key:world[roles[key]][:3,3];x=pos('rupperarm')-pos('lupperarm');up=pos('head')-pos('hips' if 'hips' in roles else 'spine');z=np.cross(x,up)
    require(np.linalg.norm(x)>1e-8 and np.linalg.norm(z)>1e-8,'Degenerate shoulder/torso frame.');x/=np.linalg.norm(x);z/=np.linalg.norm(z)
    return order,parents,rot,rest,roles,R.from_matrix(np.column_stack((x,np.cross(z,x),z)))


def preview(body, body_bin, motion, motion_bin, clip=0):
    import numpy as np
    from scipy.spatial.transform import Rotation as R,Slerp
    doc=copy.deepcopy(body);so,sp,sr,srest,smap,sbasis=skeleton(motion);order,parent,rot,rest,dmap,dbasis=skeleton(doc)
    require(0<=clip<len(motion.get('animations',[])),'Select a motion containing a bone animation.');a=motion['animations'][clip]
    require(doc.get('skins') and doc.get('meshes'),'No skinned character to animate.');weighted={i for s in doc['skins'] for i in s['joints']};mapping={dst:smap[key] for key,dst in dmap.items() if key in smap and dst in weighted}
    require(len(mapping)>=8,'Fewer than eight shared deform bones. Retarget the rig in a modeling tool.')
    def column(i,width):
        ac=motion['accessors'][i];v=motion['bufferViews'][ac['bufferView']];n=ac['count'];stride=v.get('byteStride',4*width);off=ac.get('byteOffset',0);start=v.get('byteOffset',0)
        require(v['buffer']==0 and ac['componentType']==5126 and ac['type']=={1:'SCALAR',4:'VEC4'}[width] and 'sparse' not in ac and 0<n<=100000 and stride>=width*4 and 0<=off<=v['byteLength']-(n-1)*stride-4*width and 0<=start<=len(motion_bin)-v['byteLength'],'Invalid motion accessor.')
        data=np.ndarray((n,width),dtype='<f4',buffer=motion_bin,offset=start+off,strides=(stride,4)).astype(float);require(np.isfinite(data).all(),'Non-finite motion samples.');return data
    tracks={};low=float('inf');high=0.
    for c in a['channels']:
        t=c['target'];i=t.get('node');kind=t['path']
        if kind=='scale':raise ValueError('Bake scale changes into a rotation-only humanoid clip.')
        if kind!='rotation':continue  # in place: never import skeleton translation, root travel or face morphs
        require(i in srest and i not in tracks,'Duplicate or unknown motion target.');sam=a['samplers'][c['sampler']];time=column(sam['input'],1)[:,0];q=column(sam['output'],4);mode=sam.get('interpolation','LINEAR')
        require(len(time)==len(q) and (np.diff(time)>0).all() and time[0]>=0 and time[-1]<=180 and mode in ('STEP','LINEAR') and np.allclose(np.linalg.norm(q,axis=1),1,atol=.004),'Expected a baked rotation clip of at most 180 s.')
        r=R.from_quat(q);tracks[i]=(time,r,Slerp(time,r) if len(time)>1 and mode=='LINEAR' else None);low=min(low,time[0]);high=max(high,time[-1])
    require(high>low and not set(mapping.values()).isdisjoint(tracks),'No animated character joints.')
    times=np.linspace(low,high,int(np.ceil((high-low)*30))+1);values={i:[] for i in mapping};align=dbasis*sbasis.inv()
    for at in times:
        source={};dest={}
        for i in so:
            q=sr[i]
            if i in tracks:
                t,rs,lerp=tracks[i];x=np.clip(at,t[0],t[-1]);q=lerp(x) if lerp else rs[max(0,np.searchsorted(t,x,side='right')-1)]
            source[i]=source[sp[i]]*q if i in sp else q
        for i in order:
            p=dest[parent[i]] if i in parent else R.identity()
            if i not in mapping:dest[i]=p*rot[i];continue
            j=mapping[i];dest[i]=align*(source[j]*srest[j].inv())*align.inv()*rest[i];q=(p.inv()*dest[i]).as_quat()
            if values[i] and q@values[i][-1]<0:q=-q
            values[i].append(q)
    buf=bytearray(body_bin);samplers=[];channels=[]
    def append(array,kind):
        buf.extend(b'\x00'*(-len(buf)%4));raw=np.asarray(array,dtype='<f4').tobytes();v={'buffer':0,'byteOffset':len(buf),'byteLength':len(raw)};buf.extend(raw);doc['bufferViews'].append(v);ac=dict(bufferView=len(doc['bufferViews'])-1,componentType=5126,count=len(array),type=kind)
        if kind=='SCALAR':ac.update(min=[float(np.min(array))],max=[float(np.max(array))]);
        doc['accessors'].append(ac);return len(doc['accessors'])-1
    ts=append(times-low,'SCALAR')
    for i,qs in values.items():
        require('matrix' not in doc['nodes'][i],'Export animated joints as TRS before retargeting.');channels.append(dict(sampler=len(samplers),target=dict(node=i,path='rotation')));samplers.append(dict(input=ts,output=append(qs,'VEC4'),interpolation='LINEAR'))
    doc['animations']=[dict(name='In-place motion preview',channels=channels,samplers=samplers)];doc['buffers'][0]['byteLength']=len(buf);return doc,bytes(buf)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('character',type=Path);p.add_argument('visual',type=Path);p.add_argument('--motion',type=Path);p.add_argument('--preview',type=Path);p.add_argument('--clip',type=int,default=0);p.add_argument('--fbx-tool',type=Path);a=p.parse_args()
    require(bool(a.motion)==bool(a.preview),'Use --motion and --preview together.');outs=[a.visual]+([a.preview] if a.preview else []);require(len({q.resolve() for q in outs})==len(outs) and all(q.suffix.lower()=='.glb' and not q.exists() for q in outs),'Choose new, distinct .glb outputs.')
    with tempfile.TemporaryDirectory() as tmp:
        body,data=load(a.character,a.fbx_tool,Path(tmp));require(body.get('meshes'),'This is a motion, not a character with geometry.');body.pop('animations',None)
        extra=None
        if a.motion:
            motion,binary=load(a.motion,a.fbx_tool,Path(tmp));extra=preview(body,data,motion,binary,a.clip)
        with a.visual.open('xb') as f:f.write(encoded(body,data))
        print('Player visual (choose in Files):',a.visual)
        if extra:
            with a.preview.open('xb') as f:f.write(encoded(*extra))
            print('Animated desktop preview (not a Granny motion replacement):',a.preview)

if __name__=='__main__':main()
