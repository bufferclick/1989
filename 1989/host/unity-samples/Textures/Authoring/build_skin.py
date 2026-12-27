"""Build a rig-compatible GLB from your own indexed geometry, or original diagnostic geometry.

python build_skin.py skin-rig.json first.glb --probe narrow
python build_skin.py skin-rig.json second.glb --probe wide
python build_skin.py skin-rig.json my-visual.glb --geometry my-visual.json

The rig is exported from a renderer the project owner controls. No original vertices,
weights, animation tracks, textures or collision shapes are needed from the game.
"""
import argparse,json,math,struct
from pathlib import Path


def need(ok,why):
    if not ok:raise ValueError(why)


def vector(values,n):
    need(isinstance(values,list) and len(values)==n and all(type(x) in (int,float) and math.isfinite(x) and abs(x)<1e6 for x in values),'Expected finite numeric vector')
    return values


def times(a,b):
    return [sum(a[4*k+r]*b[4*c+k] for k in range(4)) for c in range(4) for r in range(4)]


IDENTITY=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]


def rig(doc):
    need(doc['format']=='1989.skin-rig/1','Unknown rig format');bones=doc['bones'];need(1<=len(bones)<=256,'Use 1–256 bones')
    names=set();world={}
    def rest(i,path):
        if i in world:return world[i]
        need(i not in path,'Bone cycle');b=bones[i];p=b['parent'];need(type(p) is int and -1<=p<len(bones),'Invalid parent')
        world[i]=times(rest(p,path|{i}) if p!=-1 else IDENTITY,vector(b['local'],16));return world[i]
    for i,b in enumerate(bones):
        name=b['name'];need(isinstance(name,str) and name.strip() and name not in names,'Missing or duplicate joint name');names.add(name)
        check=times(rest(i,set()),vector(b['inverseBind'],16));need(max(abs(a-b) for a,b in zip(check,IDENTITY))<.003,'Rest transform and inverse bind disagree: '+name)
    return bones,world


def probe(bones,world,style):
    # Articulated prisms, each following the established rest frame of one leg,
    # arm, spine or finger link. Two deliberately different silhouettes for A/B.
    verts=[];faces=[];wide=style=='wide'
    for i,b in enumerate(bones):
        p=b['parent'];a=world[i][12:15];z=world[p][12:15] if p>=0 else [a[0],a[1]-.10,a[2]];axis=[v-u for u,v in zip(a,z)];span=math.hypot(*axis)
        if span<.0001:continue
        d=[v/span for v in axis];base=[0,1,0] if abs(d[1])<.8 else [1,0,0];cross=lambda v,w:[v[1]*w[2]-v[2]*w[1],v[2]*w[0]-v[0]*w[2],v[0]*w[1]-v[1]*w[0]]
        x=cross(d,base);x=[v/math.hypot(*x) for v in x];y=cross(d,x);rr=span*(.33 if wide else .13);mid=[u+dd*span*.42 for u,dd in zip(a,d)]
        ring=[[v+rr*(xx*math.cos(j*math.pi/2)+yy*math.sin(j*math.pi/2)) for v,xx,yy in zip(mid,x,y)] for j in range(4)]
        for j in range(4):
            for pts in [(a,ring[(j+1)%4],ring[j]),(z,ring[j],ring[(j+1)%4])]:
                f=len(verts);n=cross([v-u for u,v in zip(pts[0],pts[1])],[v-u for u,v in zip(pts[0],pts[2])]);n=[t/math.hypot(*n) for t in n]
                for point,uv in zip(pts,([.5,.05],[.05,.95],[.95,.95])):verts.append(dict(position=point,normal=n,uv=uv,weights=[[b['name'],1.]]))
                faces.append([f,f+1,f+2])
    return dict(vertices=verts,triangles=faces)


def encode(bones,geo):
    v=geo['vertices'];faces=geo['triangles'];need(3<=len(v) and len(faces)>0,'Expected vertices and indexed triangles');indices={b['name']:i for i,b in enumerate(bones)}
    bin_=bytearray();views=[];access=[]
    def col(fmt,comp,typ,rows,**extras):
        count=0;bin_.extend(bytes(-len(bin_)%4));at=len(bin_);packer=struct.Struct('<'+fmt)
        for row in rows:bin_.extend(packer.pack(*row));count+=1
        views.append(dict(buffer=0,byteOffset=at,byteLength=len(bin_)-at));access.append(dict(bufferView=len(views)-1,componentType=comp,count=count,type=typ,**extras));return len(access)-1
    pos=[vector(row['position'],3) for row in v];norm=[vector(row['normal'],3) for row in v];uv=[vector(row['uv'],2) for row in v];joint=[];wgt=[]
    need(all(math.hypot(*p)<=1000 for p in pos) and all(.95<=math.hypot(*n)<=1.05 for n in norm),'Check units and normals')
    for row in v:
        pairs=row['weights'];need(1<=len(pairs)<=4,'Use 1–4 influences');names,weights=zip(*pairs);need(len(set(names))==len(names) and all(name in indices for name in names),'Unknown or repeated joint')
        weights=vector(list(weights),len(pairs));need(min(weights)>=0 and abs(sum(weights)-1)<.001,'Normalize weights');joint.append([indices[n] for n in names]+[0]*(4-len(pairs)));wgt.append(weights+[0.]*(4-len(pairs)))
    attrs=dict(POSITION=col('3f',5126,'VEC3',pos,min=list(map(min,zip(*pos))),max=list(map(max,zip(*pos)))),NORMAL=col('3f',5126,'VEC3',norm),TEXCOORD_0=col('2f',5126,'VEC2',uv),JOINTS_0=col('4B',5121,'VEC4',joint),WEIGHTS_0=col('4f',5126,'VEC4',wgt))
    need(all(isinstance(t,list) and len(t)==3 and all(type(i) is int and 0<=i<len(v) for i in t) for t in faces),'Invalid triangle')
    index_fmt=('H',5123) if len(v)<=65536 else ('I',5125)
    ix=col(*index_fmt,'SCALAR',([i] for t in faces for i in t));ib=col('16f',5126,'MAT4',(b['inverseBind'] for b in bones));n=len(bin_);bin_.extend(bytes(-n%4));nodes=[dict(name=b['name'],matrix=b['local']) for b in bones];roots=[]
    for i,b in enumerate(bones):
        if b['parent']<0:roots.append(i)
        else:nodes[b['parent']].setdefault('children',[]).append(i)
    roots.append(len(nodes));nodes.append(dict(name='Custom visual',mesh=0,skin=0));doc=dict(asset=dict(version='2.0',generator='1989 original skin author'),scene=0,scenes=[dict(nodes=roots)],nodes=nodes,meshes=[dict(primitives=[dict(mode=4,indices=ix,attributes=attrs)])],skins=[dict(joints=list(range(len(bones))),inverseBindMatrices=ib)],buffers=[dict(byteLength=n)],accessors=access,bufferViews=views)
    text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode();text+=b' '*(-len(text)%4);size=28+len(text)+len(bin_);need(size<2**31,'GLB exceeds the Android addressable range');return struct.pack('<4sIIII',b'glTF',2,size,len(text),0x4e4f534a)+text+struct.pack('<II',len(bin_),0x004e4942)+bin_


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rig',type=Path);p.add_argument('out',type=Path);how=p.add_mutually_exclusive_group(required=True);how.add_argument('--probe',choices=('narrow','wide'));how.add_argument('--geometry',type=Path);a=p.parse_args()
    def load(path,limit):need(0<path.stat().st_size<=limit,'Input exceeded size limit');return json.loads(path.read_bytes())
    bones,world=rig(load(a.rig,1024**2));geo=probe(bones,world,a.probe) if a.probe else load(a.geometry,256*1024**2);data=encode(bones,geo)
    with a.out.open('xb') as f:f.write(data)
    print(f'{len(geo["vertices"])} vertices · {len(geo["triangles"])} triangles · {len(data)} bytes. Test on the target renderer.')
if __name__=='__main__':main()
