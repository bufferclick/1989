"""Disposable camera observing the actual live renderer on its ORIGINAL layer.
Do not change layers, disable scripts or duplicate a renderer to isolate its image.
The device test has a blank-geometry control: if scenery occupies this view the
visual comparison is inconclusive, not a pass.
"""
import math
from selector import Bank,add,ref,require,rotate


def add_camera(level,visual):
    b=Bank(level.sf,level);sf=b.sf;actor=visual.read_typetree()
    go=actor['m_GameObject']['m_PathID'];holder=b.named('Entities/Granny-Stuff/GrannyParent').path_id
    layer=sf.objects[go].read().m_Layer;require(0<=layer<32,'Invalid stock visual layer')
    # Bound this view from authored *joint* positions in the navigation parent's
    # local frame, not from a guessed Granny height, incoming GLB or world spawn.
    def point(t,stop,p=(0.,0.,0.)):
        seen=set()
        while t!=stop:
            require(t and t not in seen and len(seen)<80,'Bone is not under the living actor');seen.add(t)
            row=sf.objects[t].read_typetree();s=row['m_LocalScale'];q=row['m_LocalRotation'];v=row['m_LocalPosition']
            p=add(tuple(v[k] for k in 'xyz'),rotate(tuple(q[k] for k in 'xyzw'),tuple(x*s[k] for x,k in zip(p,'xyz'))));t=row['m_Father']['m_PathID']
        return p
    bones=[point(p['m_PathID'],holder) for p in actor['m_Bones']];axes=list(zip(*bones))
    lo=[min(a) for a in axes];hi=[max(a) for a in axes];scale=[math.dist(point(holder,0),point(holder,0,tuple(float(j==i) for j in range(3)))) for i in range(3)]
    require(min(scale)>0 and all(math.isfinite(n) for n in lo+hi+scale),'Invalid observer transform')
    span=max((hi[1]-lo[1])*scale[1],(hi[0]-lo[0])*scale[0]);require(.08<span<40,'Unexpected actor size in game units')
    # Look at a short slab containing Granny, excluding distant same-layer geometry.
    depth=max((hi[2]-lo[2])*scale[2],.1);near=.05;pad=.32*span
    pos=((lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5,lo[2]-(pad+near)/scale[2]);g,_=b.trans('Disposable live visual camera',holder,pos=pos)
    proto=next(o for o in sf.objects.values() if o.type.name=='Camera' and o.read_typetree()['m_TargetTexture']==ref(0));cam=proto.read_typetree()
    cam.update(m_GameObject=ref(g),m_Enabled=True,m_ClearFlags=2,m_BackGroundColor={'r':0.,'g':1.,'b':0.,'a':1.},m_projectionMatrixMode=1,m_NormalizedViewPortRect=dict(x=.67,y=.43,width=.30,height=.50),orthographic=True,m_Depth=77.,m_CullingMask={'m_Bits':1<<layer},m_TargetTexture=ref(0),m_TargetDisplay=0,m_HDR=False,m_AllowMSAA=False,m_OcclusionCulling=False)
    cam.update({'orthographic size':.82*span,'near clip plane':near,'far clip plane':near+2*pad+depth});b.component(g,b.insert(proto,cam))
    print(f'::notice title=Disposable living actor view::original layer {layer}; {len(bones)} joint positions; span {span:.3f}; depth {depth:.3f}; no existing visual, script or layer edited',flush=True)
    return b.finish()
