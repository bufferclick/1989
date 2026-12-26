"""Identify the mobile player's authored wake animation and its consumers, not executable code.
Read only builtin Unity object names, Animation/Animator bindings and candidate clip timing.
"""
import collections,json,re,sys,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stock-lab'))
from plain_scenes import banks
from UnityPy import Environment
from UnityPy.streams import EndianBinaryReader
from UnityPy.files.SerializedFile import SerializedFile

MATCH=re.compile(r'wak|ris(e|ing)|get.?up|stand.?up|start.?day|day.?start|new.?day|intro|begin|bed|start.?cam|player.?start|start.?player|start.?anim|open.?eye|day.?one',re.I)

def scan(apk):
    data,summary=banks(apk,re.compile(r'level\d+|(?:globalgamemanagers|resources|sharedassets\d+)\.assets'))
    env=Environment();files={k:SerializedFile(EndianBinaryReader(v),parent=env,name=k) for k,v in data.items()}; out={'scope':summary,'clips':[],'owners':[],'controllers':[],'sceneNodes':[],'loginButtons':[]};cand=set();clip_names={};ctl_names={}
    def ref(sf,p):
        idx=p.m_FileID
        return (sf.name if idx==0 else sf.externals[idx-1].path.split('/')[-1] if 1<=idx<=len(sf.externals) else '?',p.m_PathID)
    for k,sf in files.items():
        for o in sf.objects.values():
            if o.type.name!='AnimationClip':continue
            name=o.peek_name() or '';key=(k,o.path_id);clip_names[key]=name
            if not MATCH.search(name):continue
            t=o.read_typetree(); mus=t.get('m_MuscleClip',{}); keys={key:[len(c.get('curve',{}).get('m_Curve',[])) for c in t.get(key,[])] for key in ('m_PositionCurves','m_EulerCurves','m_RotationCurves','m_ScaleCurves','m_FloatCurves','m_CompressedRotationCurves')}
            out['clips'].append(dict(bank=k,id=o.path_id,name=name,legacy=t.get('m_Legacy'),keys=keys,fps=t.get('m_SampleRate'),start=mus.get('m_StartTime'),stop=mus.get('m_StopTime'),events=[e.get('time') for e in t.get('m_Events',[])],bytes=o.byte_size));cand.add(key)
    for k,sf in files.items():
        for o in sf.objects.values():
            if o.type.name!='AnimatorController':continue
            n=o.peek_name() or '';c=o.read();keys=[ref(sf,p) for p in c.m_AnimationClips];ctl_names[k,o.path_id]=n
            if any(key in cand for key in keys) or MATCH.search(n):
                out['controllers'].append(dict(bank=k,id=o.path_id,name=n,clips=[clip_names.get(key) for key in keys][:150]));cand.add((k,o.path_id))
    for k,sf in files.items():
        if not k.startswith('level'):continue
        objs=sf.objects; names={o.path_id:o.peek_name() for o in objs.values() if o.type.name=='GameObject'};parent={};tr={}
        for o in objs.values():
            if o.type.name in ('Transform','RectTransform'):
                t=o.read();tr[o.path_id]=t.m_GameObject.m_PathID;parent[t.m_GameObject.m_PathID]=t.m_Father.m_PathID
        def path(go):
            result=[]
            while go in names and len(result)<28:result.append(names[go]);go=tr.get(parent.get(go))
            return '/'.join(reversed(result))
        for go,n in names.items():
            if MATCH.search(n or '') and len(out['sceneNodes'])<380:out['sceneNodes'].append([k,path(go),[objs[c.component.m_PathID].type.name for c in objs[go].read().m_Component]])
            if k=='level0' and re.search(r'^(sign.?in|log.?in|game.?jolt|not.?signed)(b|button|icon|open|panel|menu|text)?$',n or '',re.I):out['loginButtons'].append(path(go))
        for o in objs.values():
            if o.type.name not in ('Animation','Animator'):continue
            c=o.read();go=c.m_GameObject.m_PathID
            if o.type.name=='Animation': keys=[ref(sf,p) for p in c.m_Animations];labels=[clip_names.get(key) for key in keys]
            else:keys=[ref(sf,c.m_Controller)];labels=[ctl_names.get(keys[0])]
            if any(key in cand for key in keys) or MATCH.search(names[go] or '') or re.search('player|camera',path(go),re.I):
                out['owners'].append(dict(scene=k,object=path(go),kind=o.type.name,id=o.path_id,bindings=labels[:64]))
    out['otherClipNames']=[n for n in sorted(set(clip_names.values())) if re.search('cam|player|start|day|sleep|stand',n,re.I) and not MATCH.search(n)][:200];return out
if __name__=='__main__':
    obj=scan(Path(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(obj,separators=(',',':')))
