"""Look for authored day-start/input-handoff settings, not native code or executable patches."""
from pathlib import Path
import json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stock-lab'))
from plain_scenes import banks
from UnityPy import Environment
from UnityPy.files.SerializedFile import SerializedFile
from UnityPy.streams import EndianBinaryReader

def inspect(apk):
    data,_=banks(apk,re.compile(r'level[01]|globalgamemanagers\.assets|sharedassets[01]\.assets'))
    env=Environment();sfs={k:SerializedFile(EndianBinaryReader(v),parent=env,name=k) for k,v in data.items()}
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
            try:t=o.read_typetree(nodes=o.serialized_type.node) if o.serialized_type.node else {};fields={n:v for n,v in t.items() if n not in {'m_GameObject','m_Script','m_Name','m_Enabled'} and isinstance(v,(bool,float,int))}
            except Exception:fields={}
            select[script]=[go,script,o.path_id,o.byte_size,fields]
        hits+=[[k,*row] for row in select.values()]
    return dict(objects=hits,classes=sorted(s for s in names if timing.search(s)))
if __name__=='__main__':
    result=inspect(Path(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
