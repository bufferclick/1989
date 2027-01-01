"""Read the pinned game's actual actor destinations, visual slots and mobile input fields. Metadata only."""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'intro-lab'),str(ROOT/'spawn-lab')]
from selector import Bank
from survey import Level
from recipe import ASSET,stock_zip

def inspect(apk):
    with stock_zip(apk) as z:level=Level(z,z.read(ASSET))
    bank=Bank(level.sf,level);sf=bank.sf
    records={}
    def log(name,row):records.setdefault(name,[]).append(row)
    def target(v):
        if isinstance(v,list):return [target(x) for x in v][:12]
        if not isinstance(v,dict) or 'm_PathID' not in v:return v
        o=sf.objects.get(v['m_PathID']) if v['m_FileID']==0 else None
        if not o:return v
        g=o.path_id if o.type.name=='GameObject' else getattr(o.parse_monobehaviour_head() if o.type.name=='MonoBehaviour' else o.read(),'m_GameObject',None);g=getattr(g,'m_PathID',g)
        return [o.path_id,level.path(g),[round(x,2) for x in bank.world(level.tr[g].path_id)]] if g in level.tr else v
    # Compare joint-to-joint lengths in the *authored game* to the mesh bind.
    # A bind-space arm span is not, in general, the span in the enemy's frame.
    sys.path.insert(0,str(ROOT/'skin-studio'));from actor_pose import actor_pose
    for o in sf.objects.values():
        if o.type.name in ('MeshRenderer','SkinnedMeshRenderer'):
            v=o.read_typetree();path=level.path(v['m_GameObject']['m_PathID']);
            if path.startswith('Entities/Granny-Stuff/GrannyParent/GrannyTest6/'):
                if o.type.name=='SkinnedMeshRenderer' and path.endswith('/GrannyTest6/Granny'):
                    matrices=list(actor_pose(bank,v).items())
                    for i in range(0,len(matrices),10):
                        print('::notice title=Living deform pose '+str(i//10)+'::'+json.dumps({k:[round(x,9) for x in a] for k,a in matrices[i:i+10]},separators=(',',':')))
                log('Living visual component',[path,o.path_id,o.type.name,bool(v['m_Enabled']),v.get('m_Mesh'),v['m_Materials']]);
        if o.type.name!='MonoBehaviour':continue
        asm,name=level.script(o);go=o.parse_monobehaviour_head().m_GameObject.m_PathID;path=level.path(go)
        if name=='EnemyController' or (asm=='Assembly-CSharp' and re.search('grandpa|mobilefps|joystick',name,re.I)):
            v=level.typed(o);keys=[k for k in v if re.search('spawn|start|pos\d|position|joystick|camera|touch|pointer|look|axis|control',k,re.I)];log('Actor and input bindings',[name,path,{k:target(v[k]) for k in keys}])
        if asm=='Assembly-CSharp' and re.search('fpscounter|framerate|saturat|colorgrad',name,re.I):log('Game presentation component',[name,path,list(level.typed(o))])
    for g,name in level.names.items():
        path=level.path(g)
        if re.search(r'grandpa.*(spawn|startpos)|(spawn|startpos).*grandpa',path,re.I) and len(path.split('/'))<8:log('Grandpa marker',[path,[round(v,2) for v in bank.world(level.tr[g].path_id)]])
    for name,rows in records.items():
        if name=='Actor and input bindings':
            for row in rows:
                if row[0]=='EnemyController':logrow=json.dumps(row,separators=(',',':'));print('::notice title=Enemy destinations::'+logrow)
            rows=[[r[0],r[1],list(r[2])] for r in rows if r[0]!='EnemyController']
        print('::notice title='+name+'::'+json.dumps(rows,separators=(',',':'))[:11000])
    nodes=[(bank.world(tr.path_id),level.path(go)) for go,tr in level.tr.items() if level.path(go).startswith("Granny's House/") and re.search('crossbow|garage|backyard|carbody|weaponsroom|weaponroom|saferoom|kitchen|sauna|playhouse|livingroom|sewer|basement|groundfloor',level.names[go],re.I)]
    import math
    near={}
    for tr in level.tr.values():
        path=bank.path(tr.path_id)
        if re.search('grandpa(startpos|spawn)|grandpa_spawnpoints/|grandpastart',path,re.I):
            p=bank.world(tr.path_id);near[path]=[[round(math.dist(p,q),2),n] for q,n in sorted(nodes,key=lambda v:math.dist(p,v[0]))[:4]]
    print('::notice title=Nearby location landmarks::'+json.dumps(near,separators=(',',':'))[:9000])
    from spawn_surroundings import surroundings
    grandpa={f'GrandpaStartPos{i}':bank.world(bank.named(f'Entities/Grandpa-Stuff/Grandpa_SpawnPoints/GrandpaStartPos{i}').path_id) for i in range(1,5)}
    for marker,summary in surroundings(level,bank,grandpa).items():
        print('::notice title=Authored surroundings '+marker+'::'+json.dumps(summary,separators=(',',':')),flush=True)
if __name__=='__main__':inspect(Path(sys.argv[1]))
