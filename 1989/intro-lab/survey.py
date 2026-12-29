"""Inspect the authored intro/HUD hierarchy and ordinary UI component schemas on the pinned input."""
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wake-lab'))
from recipe import ASSET,directory,stock_zip,select,read
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
from UnityPy.helpers.TypeTreeNode import TypeTreeNode

class Level:
    def __init__(self,z,raw):
        data,_=select(raw,re.compile(r'level1|globalgamemanagers\.assets|sharedassets1\.assets'))
        self.sf=sf=read(data['level1']);self.scripts=read(data['globalgamemanagers.assets']);self.shared=read(data['sharedassets1.assets']);self.nodes={}
        self.tt=tt=TypeTreeGenerator('2022.3.62f2');md,=[n for n in z.namelist() if n.endswith('/global-metadata.dat')];tt.load_il2cpp(z.read('lib/arm64-v8a/libil2cpp.so'),z.read(md));tt.set_add_mono_behaviour_root_nodes(True)
        self.tr={};self.trgo={};self.parent={};self.active={};self.names={}
        for o in sf.objects.values():
            if o.type.name in ('Transform','RectTransform'):
                t=o.read();go=t.m_GameObject.m_PathID;self.tr[go]=o;self.trgo[o.path_id]=go;self.parent[go]=t.m_Father.m_PathID
            elif o.type.name=='GameObject':self.names[o.path_id]=o.peek_name();self.active[o.path_id]=o.read().m_IsActive
    def path(self,i):
        p=[]
        while i in self.names and len(p)<60:p.append(self.names[i]);i=self.trgo.get(self.parent.get(i))
        return '/'.join(reversed(p))
    def script(self,o):
        ptr=o.parse_monobehaviour_head().m_Script;s=self.scripts.objects[ptr.m_PathID].read();return s.m_AssemblyName,(s.m_Namespace+'.' if s.m_Namespace else '')+s.m_ClassName
    def node(self,o):
        script=self.script(o)
        if script not in self.nodes:
            # The generated root omits the native byte alignment on m_Enabled.
            # Cloning an opaque header in place masked this; a cross-scene relay
            # needs to independently remap a *real* MonoScript PPtr.
            nodes=self.tt.get_nodes(*script)
            self.nodes[script]=TypeTreeNode.from_list([TypeTreeNode(v.m_Level,v.m_Type,v.m_Name,0,0,m_MetaFlag=v.m_MetaFlag | (0x4000 if script==('UnityEngine.UI','UnityEngine.UI.InputField') and v.m_Level==1 and v.m_Name=='m_Enabled' else 0)) for v in nodes])
        return self.nodes[script]
    def typed(self,o):return o.read_typetree(nodes=self.node(o),check_read=True)

def inspect(apk):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);l=Level(z,raw)
    sf=l.sf;types={};found={};scene=directory(raw)[3];days=sf.objects[26563];assert l.script(days)==('Assembly-CSharp','Days');f=l.typed(days);refs={}
    for k,v in f.items():
        if isinstance(v,dict) and v.get('m_FileID')==0 and v.get('m_PathID') in sf.objects:
            o=sf.objects[v['m_PathID']];i=o.path_id if o.type.name=='GameObject' else (getattr(o.parse_monobehaviour_head() if o.type.name=='MonoBehaviour' else o.read(),'m_GameObject',None) or 0);i=getattr(i,'m_PathID',i)
            refs[k]=[o.type.name,l.path(i),i,l.active.get(i)]
    for o in sf.objects.values():
        if o.type.name=='MonoBehaviour':
            a,n=l.script(o);key=a+':'+n
            if key in types:continue
            types[key]=o.path_id
            if n in ('UnityEngine.UI.Slider','UnityEngine.UI.Toggle','UnityEngine.UI.ToggleGroup','UnityEngine.EventSystems.EventTrigger') or re.search(r'event|activat|trigger|intro|day|awake|listener|signal',n,re.I) and a=='Assembly-CSharp':
                try:
                    t=l.typed(o);fields=list(t) if n.startswith('UnityEngine.') else [k for k,v in t.items() if isinstance(v,dict) and 'm_PersistentCalls' in v];
                    if fields:found[key]=[o.path_id,o.type_id,fields]
                except Exception as e:found[key]=['unavailable',str(e)[:60]]
    return {'banks':{k:scene[k] for k in ('level0','level1','sharedassets1.assets')},'days':refs,'ui':found,'candidates':[k for k in types if re.search('action|event|toggle|signal|intro|timeline|director|trigger|animator|day|awake',k,re.I)][:160],'levelClips':[(o.path_id,o.peek_name()) for o in sf.objects.values() if o.type.name=='AnimationClip'][:5], 'sharedClipRef':next((o.type_id for o in l.shared.objects.values() if o.type.name=='AnimationClip'),None)}
if __name__=='__main__':
    import base64,zlib
    result=inspect(Path(sys.argv[1]));d=base64.b64encode(zlib.compress(json.dumps(result).encode())).decode();assert len(d)<=18000
    for i in range(0,len(d),2000):print('::notice title=Intro scene fields::'+str(i)+' '+d[i:i+2000])
