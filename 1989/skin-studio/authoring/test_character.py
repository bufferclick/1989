"""Generated skeletons only. Verify neutral pose and a rotated joint basis, not just JSON names."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
import numpy as np
from scipy.spatial.transform import Rotation as R
from character import encoded,load,preview,role


def figure(rolled=False):
    names=('Hips','Spine','Head','LeftArm','LeftForeArm','LeftHand','RightArm','RightForeArm','RightHand');parents=(-1,0,1,1,3,4,1,6,7)
    positions=((0,0,0),(0,1,0),(0,1,0),(1,0,0),(.6,0,0),(.5,0,0),(-1,0,0),(-.6,0,0),(-.5,0,0));ns=[]
    for i,(n,p,pos) in enumerate(zip(names,parents,positions)):
        ns.append(dict(name=('mixamorig:' if rolled else '')+n,translation=pos))
        if p>=0:ns[p].setdefault('children',[]).append(i)
    if rolled:ns[3]['rotation']=R.from_euler('x',90,degrees=True).as_quat().tolist()
    return dict(asset=dict(version='2.0'),nodes=ns,buffers=[dict(byteLength=0)],meshes=[{}],skins=[dict(joints=list(range(9)))],bufferViews=[],accessors=[])


def motion():
    m=figure();q=R.from_euler('z',[0,60],degrees=True).as_quat();data=struct.pack('<2f',0,1)+np.array(q,'<f4').tobytes();m.update(bufferViews=[dict(buffer=0,byteLength=8),dict(buffer=0,byteOffset=8,byteLength=32)],accessors=[dict(bufferView=0,type='SCALAR',componentType=5126,count=2),dict(bufferView=1,type='VEC4',componentType=5126,count=2)],animations=[dict(channels=[dict(sampler=0,target=dict(node=3,path='rotation'))],samplers=[dict(input=0,output=1)])]);return m,data


class ArtTest(unittest.TestCase):
    def test_rotation_relative_to_target_rest_not_raw_source_quaternion(self):
        target=figure(True);m,b=motion();doc,buf=preview(target,b'',m,b);self.assertEqual(doc['nodes'],target['nodes']);self.assertNotIn('animations',target)
        a=doc['animations'][0];channel=next(c for c in a['channels'] if c['target']['node']==3);sam=a['samplers'][channel['sampler']];ac=doc['accessors'][sam['output']];off=doc['bufferViews'][ac['bufferView']]['byteOffset'];track=R.from_quat(np.frombuffer(buf,dtype='<f4',count=4*ac['count'],offset=off).reshape(-1,4));rest=R.from_euler('x',90,degrees=True)
        for frame,deg in [(0,0),(15,30),(30,60)]:np.testing.assert_allclose(track[frame].as_matrix(),(R.from_euler('z',deg,degrees=True)*rest).as_matrix(),atol=1e-6)
        self.assertFalse(any(c['target']['path']!='rotation' for c in a['channels']))
    def test_no_guessing_from_a_filename_or_a_broken_animation(self):
        m,b=motion();target=figure();target['skins']=[]
        with self.assertRaisesRegex(ValueError,'skinned'):preview(target,b'',m,b)
        with self.assertRaisesRegex(ValueError,'accessor'):preview(figure(),b'',m,b[:-1])
        self.assertEqual(role('mixamorig:RightForeArm'),role('Bip01 R Forearm'))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'unrelated.glb';p.write_bytes(encoded(figure(),b'')[:-1]);
            with self.assertRaises(ValueError):load(p,None,Path(d))
