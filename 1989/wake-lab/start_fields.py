"""Look for authored day-start/input-handoff settings, not native code or executable patches."""
from pathlib import Path
import json,re,struct,sys,zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stock-lab'))
from plain_scenes import banks
from UnityPy import Environment
from UnityPy.files.SerializedFile import SerializedFile
from UnityPy.streams import EndianBinaryReader

def inspect(apk):
    data,_=banks(apk,re.compile(r'level[01]|globalgamemanagers\.assets|sharedassets[01]\.assets'))
    env=Environment();sfs={k:SerializedFile(EndianBinaryReader(v),parent=env,name=k) for k,v in data.items()}
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    tt=TypeTreeGenerator('2022.3.62f2')
    with zipfile.ZipFile(apk) as z:
        md,=[n for n in z.namelist() if n.endswith('/global-metadata.dat')]
        meta=z.read(md);magic,version=struct.unpack_from('<II',meta);assert magic==0xfab11baf and version==31
        at,n=struct.unpack_from('<II',meta,24);assert 0<at<at+n<=len(meta)
        ids=set(meta[at:at+n].split(b'\0'));known='Days PlayerBedAnim FadeSpeedText BedStageWait DayPlan PlanDay StartWait TryFastForwardBed FinishBedWakeUp SetBedPlaybackSpeed GetBedSkipSpeed SkipIntro SkipBed SkipWakeUp PreTitle ShowTitle WakeUp FadeToRoom'.split()
        identifiers={k:k.encode('ascii') in ids for k in known};assert all(identifiers[k] for k in ('Days','PlayerBedAnim','FadeSpeedText'))
        plugins=sorted(Path(name).name for name in z.namelist() if name.startswith('lib/arm64-v8a/') and name.endswith('.so'))
        tt.load_il2cpp(z.read('lib/arm64-v8a/libil2cpp.so'),meta)
    types=tt.get_monobehaviour_definitions()
    definitions={name:assembly for assembly,name in types if name in ('MainMenu','Days')}
    start_types=sorted(set(name for _,name in types if re.search(r'(skip|awake|enableevent|activation|trigger.?event|on.?enable|timescale|event.?handler|event.?relay|daystart|fastforward|bedstage|timer|cutscene|timeline|dayplan)',name,re.I)))
    stage_nodes=[]
    tt.set_add_mono_behaviour_root_nodes(True)
    hits=[];names=set();timing=re.compile('intro|day|wake|bed|start|timer|control',re.I)
    for k in ('level0','level1'):
        sf=sfs[k];select={}
        for o in sf.objects.values():
            if o.type.name!='GameObject':continue
            name=o.peek_name() or ''
            if re.search(r'(skip|fast.?forward|day.?start|time.?scale|cutscene|wake.?up|intro|bed.?stage)',name,re.I):stage_nodes.append([k,o.path_id,name])
        for o in sf.objects.values():
            if o.type.name!='MonoBehaviour':continue
            m=o.parse_monobehaviour_head();f=m.m_Script.m_FileID;bank=sf.externals[f-1].path.split('/')[-1] if f else k
            script=sfs[bank].objects[m.m_Script.m_PathID].read().m_ClassName if bank in sfs and m.m_Script.m_PathID in sfs[bank].objects else '?'
            go=sf.objects[m.m_GameObject.m_PathID].peek_name() or '';names.add(script)
            if not (timing.search(script) or go in {'PlayerCamInBed','GameManager','PlayerStartPos'}):continue
            if script in select:continue
            fields={}
            if script in ('Days','MainMenu'):
                desc=sfs[bank].objects[m.m_Script.m_PathID].read();fullname=(desc.m_Namespace+'.' if desc.m_Namespace else '')+script
                try:
                    from UnityPy.helpers.TypeTreeNode import TypeTreeNode
                    nodes=tt.get_nodes(definitions.get(fullname,desc.m_AssemblyName),fullname)
                    node=TypeTreeNode.from_list([TypeTreeNode(v.m_Level,v.m_Type,v.m_Name,0,0,m_MetaFlag=v.m_MetaFlag) for v in nodes]);t=o.read_typetree(nodes=node,check_read=True)
                except Exception as ex:
                    select[script]=[go,script,o.path_id,o.byte_size,{'schemaUnavailable':str(ex),'assembly':desc.m_AssemblyName,'type':fullname}];continue
                fields={name:(v if isinstance(v,(int,float,bool)) else type(v).__name__) for name,v in t.items() if re.search('day|intro|wake|bed|wait|timer|start|control|player|fade|delay',name,re.I)}
                fields['_scalarNames']=[n for n,v in t.items() if isinstance(v,(int,float,bool))]
            select[script]=[go,script,o.path_id,o.byte_size,fields]
        hits+=[[k,*row] for row in select.values()]
    return dict(knownTimingNames=identifiers,nativeLibraryNames=plugins,definitions=definitions,startTypes=start_types,sceneNodes=stage_nodes,objects=hits,classes=sorted(s for s in names if timing.search(s)))
if __name__=='__main__':
    result=inspect(Path(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
