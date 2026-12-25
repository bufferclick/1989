"""Original rigged triangle for the two-bone Unity test. This is NOT a Granny model.
Run `python make_skin.py Assets/Resources/RotoTestSkin.bytes`. No dependency or game data.
"""
import json,struct,sys
from pathlib import Path

def make(width=.4):
    data=bytearray();views=[];access=[]
    def add(fmt,component,typ,items):
        data.extend(b'\0'*(-len(data)%4));at=len(data);items=list(items)
        for row in items:data.extend(struct.pack('<'+fmt,*row))
        views.append(dict(buffer=0,byteOffset=at,byteLength=len(data)-at));access.append(dict(bufferView=len(views)-1,componentType=component,count=len(items),type=typ));return len(access)-1
    # Deliberately permute both positions and the order of joints relative to the rig.
    attrs=dict(POSITION=add('3f',5126,'VEC3',[(-width,0,0),(width,0,0),(0,1.4,.2)]),NORMAL=add('3f',5126,'VEC3',[(0,0,1)]*3),TEXCOORD_0=add('2f',5126,'VEC2',[(0,0),(1,0),(.5,1)]),JOINTS_0=add('4B',5121,'VEC4',[(1,0,0,0),(1,0,0,0),(0,0,0,0)]),WEIGHTS_0=add('4f',5126,'VEC4',[(1,0,0,0)]*3))
    access[attrs['POSITION']].update(min=[-width,0,0],max=[width,1.4,.2])
    ix=add('H',5123,'SCALAR',[(0,),(1,),(2,)]);identity=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];tip=identity.copy();tip[13]=-1
    ib=add('16f',5126,'MAT4',[tip,identity]);n=len(data);data.extend(b'\0'*(-n%4));doc=dict(asset={'version':'2.0'},scene=0,scenes=[{'nodes':[0,2]}],nodes=[dict(name='Root',children=[1]),dict(name='Tip',translation=[0,1,0]),dict(name='Visual',mesh=0,skin=0)],meshes=[dict(primitives=[dict(attributes=attrs,indices=ix,mode=4)])],skins=[dict(joints=[1,0],skeleton=0,inverseBindMatrices=ib)],accessors=access,bufferViews=views,buffers=[dict(byteLength=n)])
    d=json.dumps(doc,separators=(',',':')).encode();d+=b' '*(-len(d)%4);return struct.pack('<4sIIII',b'glTF',2,28+len(d)+len(data),len(d),0x4e4f534a)+d+struct.pack('<II',len(data),0x004e4942)+data
if __name__=='__main__':
    target=Path(sys.argv[1]);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(make());target.with_name('RotoWideSkin.bytes').write_bytes(make(.9))
