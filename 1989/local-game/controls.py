"""Print only the authored control-editor tree and persistent UI action names.
Used to drive the actual game screen rather than treating a preference fixture as a test."""
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'intro-lab'))
from survey import Level
from recipe import stock_zip,ASSET

def inspect(apk):
    with stock_zip(apk) as z:l=Level(z,z.read(ASSET))
    o=l.sf.objects[26978];assert l.script(o)[1]=='ControlsAndShit';print('::notice title=Layout fields::'+json.dumps(list(l.typed(o))))
    for i in l.names:
        path=l.path(i)
        if not re.search(r'control(?:s)?(?:.?position|.?manage)|customcontrol|buttonposition|change.?pos',path,re.I):continue
        go=l.sf.objects[i].read();methods=[]
        for part in go.m_Component:
            c=l.sf.objects[getattr(part,'component',part).m_PathID]
            if c.type.name=='MonoBehaviour' and l.script(c)[1] in ('UnityEngine.UI.Button','UnityEngine.UI.Slider'):
                tree=l.typed(c);methods.extend(k['m_MethodName'] for f in ('m_OnClick','m_OnValueChanged') for k in tree.get(f,{}).get('m_PersistentCalls',{}).get('m_Calls',[]))
        if methods:print('::notice title=Layout action::'+path+' '+json.dumps(methods))

if __name__=='__main__':inspect(Path(sys.argv[1]))
