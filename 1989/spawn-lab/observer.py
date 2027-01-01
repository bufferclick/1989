"""Test-only views of the real nav agent, NOT the requested/assigned destination.
A cube is parented to GrannyParent. Two orthographic cameras see only that cube,
not a waypoint or GUI label; their pixels give X/Z and X/Y in game units. Three eye-level
views from the agent supply room imagery for human review. None belong in
a shipping game or mod. Never derive a room name from the proximity of a prop.
"""
import math
from selector import ref,one,require,vec,quat,normal,empty


def add_observer(b, *, actor='Granny',layer=30,panels=(.37,.50),bearings=True,hidden=()):
    sf=b.sf;ids=sf.objects
    host_path={'Granny':'Entities/Granny-Stuff/GrannyParent','Grandpa':'Entities/Grandpa-Stuff/GranpaParent'}[actor]
    require(not any(o.type.name=='GameObject' and o.read().m_Layer==layer for o in ids.values()),'Test rendering layer is in use')
    agent=one((o for o in ids.values() if o.type.name=='NavMeshAgent' and b.path(b.tr[o.read().m_GameObject.m_PathID].path_id)==host_path),'Expected one actual '+actor+' agent')
    host=b.tr[agent.read().m_GameObject.m_PathID].path_id;go,tr=b.trans('1989 observed actor',host,layer=layer)
    b.existing(tr)['m_LocalScale']=vec((2.0,2.0,2.0))
    # Reuse the ordinary built-in cube mesh from stock. Use a stock opaque house material.
    cube=next((o.read_typetree()['m_Mesh'] for o in ids.values() if o.type.name=='MeshFilter' and (lambda p:p['m_FileID']>0 and p['m_PathID']==10202)(o.read_typetree()['m_Mesh'])),None);require(cube,'No stock cube mesh')
    walls=next((o.read_typetree()['m_Materials'][0] for o in ids.values() if o.type.name=='MeshRenderer' and 'Granny_EntireHouse' in b.path(b.tr[o.read().m_GameObject.m_PathID].path_id) and o.read_typetree()['m_Materials'] and o.read_typetree()['m_Materials'][0]['m_PathID']),None);require(walls,'No house material')
    b.component(go,b.body('MeshFilter',m_GameObject=ref(go),m_Mesh=cube))
    b.component(go,b.body('MeshRenderer',m_GameObject=ref(go),m_Enabled=True,m_RenderingLayerMask=1,m_LightmapIndex=65535,m_LightmapIndexDynamic=65535,m_Materials=[walls]))
    # Pick an active scene root with unit axes. Correct the camera's local translation.
    roots=[]
    for i,t in b.tr.items():
        v=t.read();g=ids[i].read()
        if v.m_Father.m_PathID==0 and g.m_IsActive and t.type.name=='Transform' and all(abs(getattr(v.m_LocalScale,k)-1)<.00001 for k in 'xyz') and abs(v.m_LocalRotation.w-1)<1e-6:roots.append((g.m_Name,t.path_id))
    roots.sort(key=lambda p:(p[0]!='GameManager',p[0]));root=roots[0][1];p0=b.world(root)
    cam=next(o for o in ids.values() if o.type.name=='Camera' and o.read_typetree()['m_TargetTexture']['m_PathID']==0)
    def camera(name,holder,pos,rotation,rect,ortho,depth):
        go,_=b.trans(name,holder,pos=pos,rotation=rotation);t=cam.read_typetree()
        t.update(m_GameObject=ref(go),m_Enabled=True,m_ClearFlags=2,m_BackGroundColor={'r':0.,'g':1.,'b':0.,'a':1.},m_projectionMatrixMode=1,m_NormalizedViewPortRect=dict(zip(('x','y','width','height'),rect)),orthographic=ortho,m_Depth=depth,m_CullingMask={'m_Bits':1<<layer if ortho else (2**32-1)^sum(1<<n for n in set(hidden)|{layer})},m_TargetTexture=ref(0),m_TargetDisplay=0,m_HDR=False,m_AllowMSAA=False,m_OcclusionCulling=False)
        t.update({'orthographic size':35.,'near clip plane':.1 if ortho else .6,'far clip plane':180.,'field of view':88.});b.component(go,b.insert(cam,t))
    for name,world,rot,x in [('XZ',(-12,60,-10),quat((.5**.5,0,0,.5**.5)),panels[0]),('XY',(-12,14,-60),quat((0,0,0,1)),panels[1])]:
        camera('1989 '+name,root,tuple(a-b for a,b in zip(world,p0)),rot,(x,.72,.125,.25),True,70.)
    # Looking at the agent from behind fills the picture with her dress. Look
    # *out* from eye height instead. Three bearings in the same frame avoid
    # calling a patch of wall a bedroom. Keep HUD and pause witnesses uncovered.
    if not bearings:return
    for i,yaw in enumerate((0,120,240)):
        a=math.radians(yaw)/2
        camera('1989 room bearing '+str(yaw),host,(0,1.8,0),quat((0,math.sin(a),0,math.cos(a))),(.71,.65-i*.31,.27,.30),False,71.+i)
