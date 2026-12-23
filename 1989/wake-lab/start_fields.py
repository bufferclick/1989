"""Look for authored day-start/input-handoff settings, not native code or executable patches."""
from pathlib import Path
import json,re,sys,zipfile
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
        tt.load_il2cpp(z.read('lib/arm64-v8a/libil2cpp.so'),z.read(md))
    hits=[];names=set();timing=re.compile('intro|day|wake|bed|start|timer|control',re.I)
    for k in ('level0','level1'):
        sf=sfs[k];select={}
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
                try:node=tt.get_nodes_up(desc.m_AssemblyName,fullname);t=o.read_typetree(nodes=node,check_read=True)
                except Exception as ex:
                    select[script]=[go,script,o.path_id,o.byte_size,{'schemaUnavailable':str(ex),'assembly':desc.m_AssemblyName,'type':fullname}];continue
                fields={name:(v if isinstance(v,(int,float,bool)) else type(v).__name__) for name,v in t.items() if re.search('day|intro|wake|bed|wait|timer|start|control|player|fade|delay',name,re.I)}
                fields['_scalarNames']=[n for n,v in t.items() if isinstance(v,(int,float,bool))]
            select[script]=[go,script,o.path_id,o.byte_size,fields]
        hits+=[[k,*row] for row in select.values()]
    return dict(objects=hits,classes=sorted(s for s in names if timing.search(s)))
if __name__=='__main__':
    result=inspect(Path(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
