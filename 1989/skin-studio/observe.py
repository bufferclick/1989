"""Camera for the NON-SHIPPING Android fixture. It looks at the actual living
renderer, not a duplicate of the actor or the GLB opened in a model viewer."""
from selector import Bank,ref,one,require


def add_camera(level,visual):
    b=Bank(level.sf,level);sf=b.sf;layer=30
    require(not any(o.read().m_Layer==layer for o in sf.objects.values() if o.type.name=='GameObject'),'Observer layer in use')
    go=visual.read().m_GameObject.m_PathID
    kinds={sf.objects[p['component']['m_PathID']].type.name for p in sf.objects[go].read_typetree()['m_Component']}
    require(kinds<={'Transform','SkinnedMeshRenderer'},'Observer needs a render-only object; found '+', '.join(sorted(kinds)))
    b.existing(go)['m_Layer']=layer
    parent=b.named('Entities/Granny-Stuff/GrannyParent');g,_=b.trans('Disposable live visual camera',parent.path_id,pos=(0,1.05,-4.0))
    proto=next(o for o in sf.objects.values() if o.type.name=='Camera' and o.read_typetree()['m_TargetTexture']==ref(0));cam=proto.read_typetree()
    cam.update(m_GameObject=ref(g),m_Enabled=True,m_ClearFlags=2,m_BackGroundColor={'r':0.,'g':1.,'b':0.,'a':1.},m_projectionMatrixMode=1,m_NormalizedViewPortRect=dict(x=.67,y=.43,width=.30,height=.50),orthographic=True,m_Depth=77.,m_CullingMask={'m_Bits':1<<layer},m_TargetTexture=ref(0),m_TargetDisplay=0,m_HDR=False,m_AllowMSAA=False,m_OcclusionCulling=False)
    cam.update({'orthographic size':1.65,'near clip plane':.03,'far clip plane':20.});b.component(g,b.insert(proto,cam))
    return b.finish()
