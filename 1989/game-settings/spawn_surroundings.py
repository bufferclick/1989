"""Name the *authored geometry* at a spawn, not the nearest object's origin.
A trigger containing a point may span several rooms. Keep the original path,
centre distance and local box dimensions so the evidence can be reviewed.
"""
from functools import lru_cache
from math import dist
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'spawn-lab'),str(ROOT/'intro-lab')]
from selector import rotate,Bank
from survey import Level
from recipe import ASSET,stock_zip


def surroundings(level,bank,points):
    @lru_cache(maxsize=None)
    def chain(t):
        if not t:return ()
        tr=bank.sf.objects[t].read_typetree()
        def vec(k,axes):return tuple(tr[k][a] for a in axes)
        return (*chain(tr['m_Father']['m_PathID']), (vec('m_LocalPosition','xyz'),vec('m_LocalRotation','xyzw'),vec('m_LocalScale','xyz')))

    def local(world,frames):
        p=world
        for t,(x,y,z,w),s in frames:
            if min(map(abs,s))<1e-7:return None
            v=rotate((-x,-y,-z,w),[a-b for a,b in zip(p,t)])
            p=tuple(a/b for a,b in zip(v,s))
        return p
    overlaps={k:[] for k in points};near={k:[] for k in points}
    for go,tr in level.tr.items():
        path=level.path(go)
        if not path.startswith("Granny's House/"):continue
        pos=bank.world(tr.path_id)
        for name,p in points.items():
            distance=dist(p,pos)
            if distance<9:near[name].append((round(distance,2),path))
        for c in level.sf.objects[go].read_typetree()['m_Component']:
            obj=level.sf.objects[c['component']['m_PathID']]
            if obj.type.name!='BoxCollider':continue
            v=obj.read_typetree()
            if not v['m_Enabled']:continue
            size=[v['m_Size'][a] for a in 'xyz'];cen=[v['m_Center'][a] for a in 'xyz']
            for name,p in points.items():
                loc=local(p,chain(tr.path_id))
                if loc is not None and all(abs(a-b)<=length/2+1e-4 for a,b,length in zip(loc,cen,size)):
                    overlaps[name].append(dict(path=path,collider=obj.path_id,trigger=bool(v['m_IsTrigger']),localSize=[round(a,2) for a in size]))
    return {k:dict(point=[round(x,3) for x in p],contains=overlaps[k][:20],nearbyOrigins=sorted(near[k])[:12]) for k,p in points.items()}


if __name__=='__main__':
    with stock_zip(Path(sys.argv[1])) as z:level=Level(z,z.read(ASSET))
    bank=Bank(level.sf,level)
    grandpa={f'GrandpaStartPos{i}':bank.world(bank.named(f'Entities/Grandpa-Stuff/Grandpa_SpawnPoints/GrandpaStartPos{i}').path_id) for i in range(1,5)}
    for marker,summary in surroundings(level,bank,grandpa).items():
        print('::notice title=Authored surroundings '+marker+'::'+json.dumps(summary,separators=(',',':')),flush=True)
