"""Inspect the *authored* menu controls on 1.3.3, not native code or any player's data.
Report the Shop's existing button targets and names of its local balance fields."""
import re,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'intro-lab'))
from survey import Level
from recipe import ASSET,select,read,stock_zip


def inspect(apk):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);layout=Level(z,raw);data,_=select(raw,re.compile('level0'));menu=read(data['level0']);del raw
    names={o.path_id:o.peek_name() for o in menu.objects.values() if o.type.name=='GameObject'}
    methods=[]
    for obj in menu.objects.values():
        if obj.type.name!='MonoBehaviour':continue
        _,kind=layout.script(obj);name=names[obj.parse_monobehaviour_head().m_GameObject.m_PathID]
        if kind=='MainMenu':
            print('::notice title=Shop fields::'+json.dumps([k for k in layout.typed(obj) if re.search('coin|wallet|shop|purchas|earn|save|balanc',k,re.I)]));continue
        if kind=='UnityEngine.UI.Button':
            t=layout.typed(obj);c=t['m_OnClick']['m_PersistentCalls']['m_Calls']
            for row in c:
                target=menu.objects.get(row['m_Target']['m_PathID']);method=row['m_MethodName']
                if target and target.type.name=='MonoBehaviour' and re.search('coin|shop|grandpa|purchas|^buy',name+' '+method,re.I):
                    methods.append([name,layout.script(target)[1],method])
    print('::notice title=Shop controls::'+json.dumps(methods,separators=(',',':'))[:9000])

if __name__=='__main__':inspect(Path(sys.argv[1]))
