"""Find existing display components and fixed-step settings in the pinned Mobile APK's ordinary scenes."""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'intro-lab'))
from survey import Level
from recipe import ASSET,stock_zip,select,read

def inspect(path):
    with stock_zip(path) as z:
        raw=z.read(ASSET);level=Level(z,raw);other,_=select(raw,re.compile(r'level0|globalgamemanagers'));db=read(other['globalgamemanagers']);tm,=[o.read_typetree() for o in db.objects.values() if o.type.name=='TimeManager'];print('::notice title=Engine time settings::'+json.dumps(tm))
        want=re.compile(r'fps|frame.?time|frame.?rate|performance|benchmark|profil|stats|counter',re.I)
        for name,sf in [('level0',read(other['level0'])),('level1',level.sf)]:
            records=[]
            for obj in sf.objects.values():
                if obj.type.name!='MonoBehaviour':continue
                m=obj.parse_monobehaviour_head();bank=sf.externals[m.m_Script.m_FileID-1].path.split('/')[-1] if m.m_Script.m_FileID else name
                if bank!='globalgamemanagers.assets':continue
                _,script=level.script(obj);go=sf.objects[m.m_GameObject.m_PathID];label=go.peek_name() or ''
                if want.search(script) or want.search(label):
                    if script=='MobileFPS':continue # first-person character controller, not a measurement
                    try:keys=list(level.typed(obj)) if not script.startswith('UnityEngine.') else []
                    except Exception:keys=[]
                    records.append([script,label,go.path_id,obj.path_id,keys[:35]])
            print('::notice title=Display candidates '+name+'::'+json.dumps(records,separators=(',',':'))[:5500]);
        alltypes=[k for a,k in level.tt.get_monobehaviour_definitions() if want.search(k) and a=='Assembly-CSharp'];print('::notice title=Available display component names::'+json.dumps(alltypes))
if __name__=='__main__':inspect(Path(sys.argv[1]))
