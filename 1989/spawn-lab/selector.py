"""A non-shipping Mobile 1.3.3 scene prototype. No executable patches or game input simulation.

Clone the game's actual whole-number uGUI Slider under Item Preset. Three private,
non-interactive Slider components listen to it. Each advances ONE segment of the
four-stop path: below its range it's at the start, above it it's at the end. Their
handles are nested, renderless RectTransforms in the common asset bank, not objects
in the departing title scene. The run controller reads the final Transform in place
of its random choice; other users of the original four spawn markers stay intact.
The device check, NOT the saved references, decides whether this survives scene load.
"""
import base64
import copy
import io
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE/'intro-lab'))
from survey import Level, select, read
from markers import Append, empty, encode, child, element
from bundle import header, plan
from recipe import directory, expand, sha, require, one
from scene import ref, apply_edits
from UnityPy.helpers.Tpk import get_typetree_node

COMMON = 'sharedassets0.assets'
PRESET = 'UI/SecondPart/PresetSlider'
ROOMS = ('Basement','Living room','Bedroom','Middle floor')
# Candidate starting points for on-device location review, not a published room mapping.
POINTS = ('GrannyStartPos1','GrannyStartPos3','GrannyStartPos2','GrannyStartPos4')
SLIDER = 'UnityEngine.UI.Slider'
SLIDER_TYPE = 'UnityEngine.UI.Slider, UnityEngine.UI'

def vec(p): return dict(zip('xyz', p))
def xy(x,y): return dict(x=x,y=y)
def quat(q): return dict(zip('xyzw',q))
IDENT = quat((0,0,0,1))

def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def add(a,b): return tuple(x+y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def rotate(q,v):
    u=cross(q[:3],v); w=cross(q[:3],u)
    return tuple(x+2*(q[3]*a+b) for x,a,b in zip(v,u,w))
def segment(p,q):
    d=sub(q,p); length=math.hypot(*d); require(length>1e-4,'Coincident spawn points')
    a,b,c=[v/length for v in d]; r=(0,-c,b,1+a) if a>-.9999999 else (0,1,0,0)
    r=tuple(v/math.hypot(*r) for v in r);require(math.dist(rotate(r,(length,0,0)),d)<.001,'Wrong segment orientation')
    return length,r

def ext(sf,name,idx):
    file=one((i+1 for i,e in enumerate(sf.externals) if e.path==name),'Missing shared bank '+name)
    return {'m_FileID':file,'m_PathID':idx}

def normal(o): return get_typetree_node(o.class_id,o.assets_file.version)

class Bank:
    """Keep unrelated object bodies and indices intact. Only new native types may cross banks."""
    def __init__(self,sf,level,templates=None,scene=True):
        self.sf=sf;self.level=level;self.out=Append(sf);self.rows={};self.templates={};self.tr={};self.names={}
        for o in (templates or sf).objects.values(): self.templates.setdefault(o.type.name,o)
        if scene:
            for o in sf.objects.values():
                if o.type.name in ('Transform','RectTransform'):
                    self.tr[o.read().m_GameObject.m_PathID]=o
                elif o.type.name=='GameObject': self.names[o.path_id]=o.peek_name()
    def path(self,tr):
        parts=[]
        while tr:
            t=self.sf.objects[tr].read();parts.append(self.names[t.m_GameObject.m_PathID]);tr=t.m_Father.m_PathID
            require(len(parts)<100,'Cyclic hierarchy')
        return '/'.join(reversed(parts))
    def named(self,path):
        return one((tr for i,tr in self.tr.items() if self.names[i]==path.rsplit('/',1)[-1] and self.path(tr.path_id)==path),path)
    def world(self,tr):
        p=(0.,0.,0.)
        while tr:
            t=self.sf.objects[tr].read_typetree();s=t['m_LocalScale'];q=t['m_LocalRotation'];v=t['m_LocalPosition']
            p=add(tuple(v[k] for k in 'xyz'),rotate(tuple(q[k] for k in 'xyzw'),tuple(a*s[k] for k,a in zip('xyz',p))));tr=t['m_Father']['m_PathID']
        return p
    def new(self): return next(iter(self.out.reserve(1)))
    def node(self,proto): return self.level.node(proto) if proto.type.name=='MonoBehaviour' else normal(proto)
    def existing(self,idx):
        if idx not in self.rows:
            o=self.sf.objects[idx];n=self.node(o);v=o.read_typetree(nodes=n,check_read=True)
            require(encode(n,v,self.sf)==o.get_raw_data(),'Cannot round-trip '+str(idx));self.rows[idx]=(o,v)
        return self.rows[idx][1]
    def insert(self,proto,v):
        idx=self.new();self.rows[idx]=(proto,v);return idx
    def body(self,kind,**values):return self.insert(self.templates[kind],empty(normal(self.templates[kind]))|values)
    def trans(self,name,parent=0,rect=False,pos=(0,0,0),rotation=IDENT,layer=0,**layout):
        go=self.body('GameObject',m_Name=name,m_Layer=layer,m_IsActive=True)
        typ='RectTransform' if rect else 'Transform';tr=self.body(typ,m_GameObject=ref(go),m_Father=ref(parent),m_LocalScale=vec((1,1,1)),m_LocalRotation=rotation,m_LocalPosition=vec(pos),**layout)
        self.component(go,tr)
        if parent:self.existing(parent)['m_Children'].append(ref(tr))
        return go,tr
    def component(self,go,idx): self.existing(go)['m_Component'].append({'component':ref(idx)})
    def native_index(self,proto):
        t=proto.serialized_type
        if proto.type.name=='MonoBehaviour':
            require(self.level.script(proto)==('UnityEngine.UI','UnityEngine.UI.InputField'),'Unexpected cross-bank script')
            ptr=proto.parse_monobehaviour_head().m_Script;file=ext(self.sf,proto.assets_file.externals[ptr.m_FileID-1].path,ptr.m_PathID)['m_FileID']
            index=(file,ptr.m_PathID);registered=[(v.local_serialized_file_index,v.local_identifier_in_file) for v in self.sf.script_types]+self.out.new_scripts
            if index not in registered:self.out.new_scripts.append(index);registered.append(index)
            t=copy.copy(t);t.script_type_index=registered.index(index)
            for i,other in enumerate(self.sf.types+self.out.new_types):
                if other.class_id==114 and other.script_type_index==t.script_type_index:
                    require(other.old_type_hash==t.old_type_hash and other.script_id==t.script_id,'Different UI receiver layout');return i
            self.out.new_types.append(t);return len(self.sf.types)+len(self.out.new_types)-1
        require(proto.class_id in (1,4,224,28,213,225) and t.script_type_index==-1 and not self.sf._enable_type_tree,'Unexpected cross-bank component')
        for i,other in enumerate(self.sf.types+self.out.new_types):
            if other.class_id==t.class_id:
                require(t.old_type_hash==other.old_type_hash,'Different native type layout');return i
        self.out.new_types.append(t);return len(self.sf.types)+len(self.out.new_types)-1
    def finish(self):
        for idx,(proto,v) in self.rows.items():
            data=encode(self.node(proto),v,self.sf)
            if proto.assets_file is self.sf:self.out.put(idx,proto,data)
            else:self.out.bodies[idx]=(self.native_index(proto),data)
        return self.out.finish()

def enable_in_options(bank, selector_go):
    """Keep the stock cold-title lifecycle: initialize our extra controls on Play, not on scene load."""
    # The original preset starts inactive. Eagerly activating the cloned hierarchy can
    # initialize TMP and three driven RectTransforms (shared with the next scene) while
    # Unity is still loading the title. Nothing in the new control is used on that page.
    go=bank.named('UI/FirstPart/PlayB').read().m_GameObject.m_PathID
    components=bank.sf.objects[go].read_typetree()['m_Component']
    button=one((o for row in components for o in [bank.sf.objects[row['component']['m_PathID']]]
                if o.type.name=='MonoBehaviour' and bank.level.script(o)[1]=='UnityEngine.UI.Button'), 'Stock Play button')
    button_data=bank.existing(button.path_id);calls=button_data['m_OnClick']['m_PersistentCalls']['m_Calls']
    require(not bank.existing(selector_go)['m_IsActive'], 'Room control must be dormant at the cold title')
    before=copy.deepcopy(calls)
    node=element(child(child(child(bank.node(button),'m_OnClick'),'m_PersistentCalls'),'m_Calls'))
    call=empty(node);call.update(m_Target=ref(selector_go),m_TargetAssemblyTypeName='UnityEngine.GameObject, UnityEngine.CoreModule',
                                 m_MethodName='SetActive',m_Mode=6,m_CallState=2)
    call['m_Arguments']['m_BoolArgument']=True
    calls.append(call)  # Preserve every existing listener. Re-entering Options is idempotent.
    require(calls[:-1]==before and calls[-1]['m_Target']==ref(selector_go),'Changed a stock Play action')

def clone_slider(bank):
    sf=bank.sf;root=bank.named(PRESET);go=root.read().m_GameObject.m_PathID;nodes={};scripts={};allowed={SLIDER,'TMPro.TextMeshProUGUI','UnityEngine.UI.Image'}
    def walk(i):
        for p in sf.objects[i].read_typetree()['m_Component']:
            o=sf.objects[p['component']['m_PathID']];kind=o.type.name
            if kind=='MonoBehaviour':
                s=bank.level.script(o)[1];require(s in allowed,'Unexpected preset component: '+s);scripts[o.path_id]=s
            else:require(kind in ('RectTransform','CanvasRenderer'),'Unexpected preset component: '+kind)
            nodes[o.path_id]=o
        nodes[i]=sf.objects[i]
        for ch in bank.tr[i].read().m_Children:walk(sf.objects[ch.m_PathID].read().m_GameObject.m_PathID)
    walk(go);ids={i:bank.new() for i in nodes}
    def remap(v):
        if isinstance(v,list):return [remap(x) for x in v]
        if isinstance(v,dict):
            if v.get('m_FileID')==0 and v.get('m_PathID') in ids:return ref(ids[v['m_PathID']])
            return {k:remap(w) for k,w in v.items()}
        return v
    for i,o in nodes.items():bank.rows[ids[i]]=(o,remap(o.read_typetree(nodes=bank.node(o),check_read=True)))
    newroot=ids[root.path_id];r=bank.existing(newroot);r['m_AnchoredPosition']['y']-=120;r['m_LocalPosition']['y']-=120
    bank.existing(root.read().m_Father.m_PathID)['m_Children'].append(ref(newroot))
    require(not nodes[go].read().m_IsActive,'Unexpected initial preset state')
    bank.existing(ids[go]).update(m_Name='1989 Granny spawn',m_IsActive=False)
    enable_in_options(bank,ids[go])
    sid=ids[one((i for i,k in scripts.items() if k==SLIDER),'Expected one slider')]
    slider=bank.existing(sid);slider.update(m_MinValue=0.,m_MaxValue=3.,m_Value=0.,m_WholeNumbers=True,m_Interactable=True,m_Enabled=1)
    source=one((i for i,k in scripts.items() if k=='TMPro.TextMeshProUGUI'),'Expected a single preset caption')
    # Keep the stock caption's transform (anchors, font scaling, y inset), but use its
    # rectangle as a viewport. A non-interactive, integer slider moves a four-page strip.
    # No Update loop, changed Item Preset listener, pointer handler or game script.
    label_go=nodes[source].parse_monobehaviour_head().m_GameObject.m_PathID
    viewport=ids[bank.tr[label_go].path_id];layer=bank.existing(ids[label_go])['m_Layer']
    cap=bank.existing(ids[source]);font=copy.deepcopy(cap);cap['m_text']='';cap['m_RaycastTarget']=False
    # The stock label's hierarchy scales the child coordinates. A 420-unit stride
    # left neighbouring TMP strings visible inside its mask on Android. Drive whole
    # pages beyond the entire Canvas instead, without depending on stencil clipping.
    step=16384
    center=xy(.5,.5);left=xy(0,.5)
    # The new caption is wider than "Item Preset Chooser" but doesn't wrap over its rail.
    bank.existing(viewport)['m_SizeDelta']['x']=max(400,bank.existing(viewport)['m_SizeDelta']['x'])
    rg,rail=bank.trans('Caption track',viewport,rect=True,layer=layer,m_AnchorMin=center,m_AnchorMax=center,m_Pivot=left,m_SizeDelta=xy(3*step,60))
    _,page=bank.trans('Current caption',rail,rect=True,layer=layer,m_AnchorMin=left,m_AnchorMax=left,m_Pivot=center)
    for n,room in enumerate(ROOMS):
        name='Granny spawn ('+room+')';g,_=bank.trans(name,page,rect=True,layer=layer,m_AnchorMin=center,m_AnchorMax=center,m_Pivot=center,m_AnchoredPosition=xy(-step*n,0),m_SizeDelta=xy(400,60))
        bank.component(g,bank.body('CanvasRenderer',m_GameObject=ref(g),m_CullTransparentMesh=True))
        bank.component(g,bank.insert(nodes[source],font|dict(m_GameObject=ref(g),m_text=name,m_RaycastTarget=False,m_enableWordWrapping=False)))
    proto=bank.rows[sid][0];relay=empty(bank.node(proto));relay.update(m_GameObject=ref(rg),m_Script=slider['m_Script'],m_Enabled=1,m_Interactable=False,m_MinValue=0.,m_MaxValue=3.,m_Value=0.,m_WholeNumbers=True,m_HandleRect=ref(page))
    idx=bank.insert(proto,relay);bank.component(rg,idx)
    return sid,newroot,idx

def calls(bank,proto,slider):
    out=slider['m_OnValueChanged']['m_PersistentCalls']['m_Calls'];out[:]=[c for c in out if c['m_MethodName']=='OnClickSound']
    node=element(child(child(child(bank.node(proto),'m_OnValueChanged'),'m_PersistentCalls'),'m_Calls'))
    def listen(target):
        call=empty(node);call.update(m_Target=ref(target),m_TargetAssemblyTypeName=SLIDER_TYPE,m_MethodName='set_value',m_Mode=0,m_CallState=2);out.append(call)
    return listen

def author(z,raw,witness=False):
    level=Level(z,raw);extra,_=select(raw,re.compile(r'level0|sharedassets0\.assets'))
    return author_banks(level,extra['level0'],level.sf,extra[COMMON],witness)

def author_banks(level,title_bytes,run_scene,common_bytes,witness=False):
    if not witness:
        from gss import author as gss
        return gss(level,title_bytes,run_scene,common_bytes)
    # Historical isolated camera trial (raw Unity APK, no Android mod host).
    title=Bank(read(title_bytes),level);run=Bank(run_scene,level);common=Bank(read(common_bytes),level,title.sf,scene=False)
    markers=[run.named('Entities/Granny-Stuff/Granny_SpawnPoints/'+name).path_id for name in POINTS];points=[run.world(t) for t in markers]
    sid,visible,caption=clone_slider(title);proto,slider=title.rows[sid];listen=calls(title,proto,slider);listen(caption)
    _,parent=common.trans('1989 spawn origin',pos=points[0]);center=xy(0,.5);origin=xy(0,0)
    for i,(a,b) in enumerate(zip(points,points[1:])):
        size,q=segment(a,b)
        _,rail=common.trans(f'1989 segment {i+1}',parent,rect=True,rotation=quat(q),m_Pivot=center,m_AnchorMin=center,m_AnchorMax=center,m_SizeDelta=xy(size,0))
        _,parent=common.trans(f'1989 endpoint {i+1}',rail,rect=True,rotation=quat((*(-v for v in q[:3]),q[3])),m_Pivot=center,m_AnchorMin=origin,m_AnchorMax=xy(0,1))
        go,_=title.trans(f'1989 range {i+1}',visible,rect=True)
        relay=empty(title.node(proto));relay.update(m_GameObject=ref(go),m_Script=slider['m_Script'],m_Enabled=1,m_MinValue=float(i),m_MaxValue=float(i+1),m_WholeNumbers=True,m_Value=float(i),m_HandleRect=ext(title.sf,COMMON,parent))
        idx=title.insert(proto,relay);title.component(go,idx);listen(idx)
    controller=one((o for o in run.sf.objects.values() if o.type.name=='MonoBehaviour' and level.script(o)==('Assembly-CSharp','EnemyController')),'Expected one enemy controller')
    t=run.existing(controller.path_id);require({t[f'Pos{i}Granny']['m_PathID'] for i in range(1,5)}==set(markers),'Unexpected enemy destinations')
    for i in range(1,5):
        require(t[f'Pos{i}Granny']['m_FileID']==0,'Expected a local marker');t[f'Pos{i}Granny']=ext(run.sf,COMMON,parent)
    if witness:
        from observer import add_observer
        add_observer(run)
    return {'level0':title.finish(),'level1':run.finish(),COMMON:common.finish()},dict(zip(ROOMS,points))

def trial_bundle(z,raw,_wake):
    ops,points=author(z,raw,witness=True);blocks,growth=plan(raw,ops);affected={row['sourceAt']:row for row in blocks};out=io.BytesIO(header(raw,blocks,growth));out.seek(0,2)
    for _,at,n,c,bits in directory(raw)[2]:
        data=raw[at:at+c];row=affected.get(at)
        if row:
            data=apply_edits(expand(data,bits&63,n),[(p,r,base64.b64decode(b)) for p,r,b in row['edits']]);require(sha(data)==row['after'],'Wrong edited block')
        out.write(data)
    print('::notice title=Assembled spawn trial::'+json.dumps({'pointsForReview':points,'editedBlocks':len(blocks),'growth':growth}),flush=True)
    return out.getvalue()

if __name__=='__main__':
    from trial import make
    make(Path(sys.argv[1]),Path(sys.argv[2]),trial_bundle)
