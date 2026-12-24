"""Inspect the serialized options controls and authored enemy spawn markers in the pinned mobile scenes.
Read-only: names/positions/references, never game executables or an input recording in an installable pack.
"""
import json,re,sys,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'intro-lab'))
from survey import Level,ASSET,stock_zip,select,read

def note(name,data):print('::notice title='+name+'::'+json.dumps(data,separators=(',',':'))[:12500],flush=True)
def run(apk):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);l=Level(z,raw);banks,_=select(raw,re.compile('level0'));menu=read(banks['level0'])
    for name,sf in [('Title',menu),('Run',l.sf)]:
        go={o.path_id:o.peek_name() for o in sf.objects.values() if o.type.name=='GameObject'};trans={};parents={};owners={}
        for o in sf.objects.values():
            if o.type.name not in ('Transform','RectTransform'):continue
            t=o.read();i=t.m_GameObject.m_PathID;trans[i]=o;parents[i]=t.m_Father.m_PathID;owners[o.path_id]=i
        def path(i):
            parts=[]
            while i in go and len(parts)<60:parts.append(go[i]);i=owners.get(parents.get(i))
            return '/'.join(reversed(parts))
        def label(i):return path(i) if i in go else path(owners[i]) if i in owners else str(i)
        matches=[];refs=[]
        for i,n in go.items():
            s=path(i)
            if name=='Title' and re.search('preset',s,re.I) or name=='Run' and re.search('(?:granny|enemy|grann).*?(?:spawn|startpos)|(?:spawn|startpos).*?(?:granny|enemy|grann)|(?:spawnpoint|positionsgrann)',s,re.I):
                obj=trans[i];t=obj.read_typetree();v=t['m_LocalPosition'];matches.append([i,obj.path_id,s,[round(v[q],3) for q in 'xyz']]);
        note(name+' spawn and preset markers',matches[:130]);actors=[]
        if name=='Run':
            scripts=l.scripts
            note('Scene and shared asset bindings', {'externals':{n:[e.path for e in f.externals] for n,f in [('title',menu),('run',l.sf)]},'sharedTypes':sorted({o.type.name for o in scripts.objects.values()}),'sharedFormat':[scripts.header.version,scripts._enable_type_tree]})
            for o in sf.objects.values():
                if o.type.name=='MonoBehaviour' and l.script(o)[1]=='EnemyController':
                    tree=l.typed(o); note('Authored Granny spawn controller fields', {k:[l.node(o).m_Children[[q.m_Name for q in l.node(o).m_Children].index(k)].m_Type,v] for k,v in tree.items() if re.fullmatch('Pos[1-4]Granny',k)})
            import math
            def world(i):
                # Composition of ordinary Transform TRS for classifying room landmarks, not the enemy AI.
                # Apply each parent's scale, quaternion rotation, then translation.
                a=b=c=0.0
                while i in trans:
                    t=trans[i].read();p,r,h=t.m_LocalPosition,t.m_LocalRotation,t.m_LocalScale
                    a,b,c=a*h.x,b*h.y,c*h.z
                    x,y,z,w=r.x,r.y,r.z,r.w
                    u,v,q=2*(y*c-z*b),2*(z*a-x*c),2*(x*b-y*a)
                    a,b,c=p.x+a+w*u+y*q-z*v,p.y+b+w*v+z*u-x*q,p.z+c+w*q+x*v-y*u
                    i=owners.get(parents.get(i))
                return [a,b,c]
            rooms={i:world(i) for i,n in go.items() if re.search('bedroom|livingroom|basement|cellar|middlefloor|hallway|bedroom|bedframe|sofa|couch',n,re.I) and i in trans};points=[]
            for i,n in go.items():
                if re.fullmatch('GrannyStartPos[1-4]',n):
                    pos=world(i);points.append([n,pos,[[path(k),round(math.dist(pos,rooms[k]),1)] for k in sorted(rooms,key=lambda k:math.dist(pos,rooms[k]))[:9]]])
            note('Rooms nearest authored spawn markers',points)
            # Check every serialized script reference to these exact GameObjects/Transforms,
            # not just fields whose name contains "spawn". Keep shared-asset IDs separate.
            marks={k for i,n in go.items() if re.fullmatch('GrannyStartPos[1-4]',n) for k in (i,trans[i].path_id)}
            needles=[struct.pack('<iq',0,k) for k in marks];links=[]
            def walk(v,p):
                if isinstance(v,dict):
                    if v.get('m_FileID')==0 and v.get('m_PathID') in marks:yield [p,label(v['m_PathID'])]
                    else:
                        for k,w in v.items():yield from walk(w,p+'.'+k)
                elif isinstance(v,list):
                    for k,w in enumerate(v):yield from walk(w,p+'['+str(k)+']')
            for o in sf.objects.values():
                if o.type.name!='MonoBehaviour':continue
                body=o.get_raw_data()
                if not any(needle in body for needle in needles):continue
                found=list(walk(l.typed(o),l.script(o)[1]))
                if found:links.append([path(o.parse_monobehaviour_head().m_GameObject.m_PathID),found])
            note('Serialized scripts referencing Granny marker objects',links)
            agents=[]
            for o in sf.objects.values():
                if o.type.name!='NavMeshAgent':continue
                i=o.read().m_GameObject.m_PathID;agents.append([path(i),world(i)])
            note('Gameplay navigation agents',agents[:70])
        else:
            controls={}
            for i in go:
                if path(i) in ('UI/SecondPart','UI/SecondPart/PresetSlider','UI/SecondPart/PresetSlider/TextOption','UI/SecondPart/PresetSlider/Handle Slide Area/Handle'):
                    tree=trans[i].read_typetree();controls[path(i)]=[go[owners[t['m_PathID']]] for t in tree['m_Children']];controls[path(i)].append({k:tree.get(k) for k in ('m_AnchoredPosition','m_SizeDelta','m_AnchorMin','m_AnchorMax','m_Pivot')})
            note('Where to place the spawn choice',controls)
        for o in sf.objects.values():
            if o.type.name!='MonoBehaviour':continue
            kind=l.script(o)[1];i=o.parse_monobehaviour_head().m_GameObject.m_PathID
            if name=='Run' and re.search('Granny|Day|EnemySpawn',kind) and not re.search('anim|sight|sound|detec',kind,re.I) and (kind not in actors):actors.append(kind)
            if name=='Run' and kind not in ('Days','AI_Granny','EnemySpawner') and 'HouseEnemy_SpawnManage' not in path(i) and not re.search('GrannyAI|EnemySpawn|GrannySpawn',kind):continue
            if name=='Title' and kind!='MainMenu' and not ('Preset' in path(i) and kind=='UnityEngine.UI.Slider'):continue
            t=l.typed(o);fields={}
            def ref(v):
                if isinstance(v,dict) and 'm_PathID' in v:return [v['m_PathID'],label(v['m_PathID'])] if v['m_FileID']==0 else [v['m_FileID'],v['m_PathID']]
                if isinstance(v,list):return [ref(x) for x in v[:16]]
                if isinstance(v,dict):return str(v)[:200]
                return v
            for k,v in t.items():
                if 'HouseEnemy_SpawnManage' in path(i) or re.search('spawn|startpos|resetpos|newpos|startpoint|preset|basement|livingroom|bedroom|middlefloor',k,re.I) or (kind=='Days' and re.search('Grann|Pos',k,re.I)) or kind.endswith('Slider') and k in ('m_MinValue','m_MaxValue','m_WholeNumbers','m_Value','m_OnValueChanged'):fields[k]=ref(v)
            if fields:refs.append([kind,o.path_id,path(i),fields]);
        note(name+' spawn component bindings',refs[:70]);
        if actors:note('Run enemy script names',actors)
if __name__=='__main__':run(Path(sys.argv[1]))
