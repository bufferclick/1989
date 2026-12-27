"""Inspect stock title/pause UI layout and audio clip bindings for the signed-copy settings.
Emits component names, authored rectangles and sound references, not source game media.
"""
import base64,json,re,sys,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'spawn-lab'),str(ROOT/'intro-lab')]
from selector import Bank
from survey import Level
from recipe import ASSET,select,stock_zip,read

def collect(apk):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);level=Level(z,raw);banks,_=select(raw,re.compile(r'level0|sharedassets0\.assets|globalgamemanagers'))
    result={};basic={'UnityEngine.UI.Button','UnityEngine.UI.Slider','UnityEngine.UI.Toggle','UnityEngine.EventSystems.EventTrigger'}
    for scene,sf in [('title',read(banks['level0'])),('house',level.sf)]:
        b=Bank(sf,level);rows=[];sounds=[]
        for g,tr in b.tr.items():
            name=b.names[g];path=b.path(tr.path_id)
            match= (scene=='title' and (path.startswith('UI/FirstPart/') and path.count('/')<=3 or ('visual' in path.lower() and path.count('/')<=5))) or (scene=='house' and ('ControlsManagement' in path or 'Pause' in path) and path.count('/')<=5)
            parts=[]
            for part in sf.objects[g].read_typetree()['m_Component']:
                o=sf.objects[part['component']['m_PathID']];kind=o.type.name if o.type.name!='MonoBehaviour' else level.script(o)[1]
                if kind=='AudioSource' and re.search(r'music|chase|theme|ambient|ambien|spider|button|click',path,re.I):
                    t=o.read_typetree();sounds.append([path,o.path_id,t['m_audioClip'] if 'm_audioClip' in t else t.get('m_Resource'),t.get('m_PlayOnAwake')])
                if not match:continue
                info=None
                if kind in basic:
                    t=level.typed(o);info=[(k,[(c['m_MethodName'],c['m_Target']) for c in v['m_PersistentCalls']['m_Calls']]) for k,v in t.items() if isinstance(v,dict) and 'm_PersistentCalls' in v]
                elif kind=='UnityEngine.UI.Image':info=level.typed(o).get('m_Sprite')
                elif kind=='TMPro.TextMeshProUGUI':info=level.typed(o)['m_text'][:55]
                if kind not in ('RectTransform','Transform','CanvasRenderer'):parts.append([kind,o.path_id,info])
            if match and tr.type.name=='RectTransform':
                t=tr.read_typetree();rows.append([path,[t[k] for k in ('m_AnchorMin','m_AnchorMax','m_AnchoredPosition','m_SizeDelta','m_LocalScale','m_Pivot')],parts]);
        extra={}
        for o in sf.objects.values():
            if o.type.name!='MonoBehaviour':continue
            kind=level.script(o)[1];g=o.parse_monobehaviour_head().m_GameObject.m_PathID
            if kind in ('ColorToyCapsule','ControlsAndShit','MainMenu') or re.search(r'^((Item)?Colou?r|ChaseMusic|Inventory|MusicManager)',kind,re.I):
                d=level.typed(o);extra[kind]=[b.path(b.tr[g].path_id),{k:v for k,v in d.items() if re.search('clip|music|sound|chase|skin|colou?r|purchas|usageUI|customized|stick',k,re.I) and len(str(v))<550},list(d)]
        result[scene]=dict(ui=rows,sounds=sounds,fields=extra)
    result['audioClips']={name:[[o.path_id,o.peek_name()] for o in sf.objects.values() if o.type.name=='AudioClip' and re.search('spider|music|chase|theme|ambient|ambien|button|click|grannymenu',o.peek_name() or '',re.I)] for name,sf in [('sharedassets0',read(banks['sharedassets0.assets'])),('sharedassets1',level.shared)]}
    return result
if __name__=='__main__':
    r=collect(Path(sys.argv[1]));b=base64.b64encode(zlib.compress(json.dumps(r,sort_keys=True,separators=(',',':')).encode())).decode();assert len(b)<84000
    for i in range(0,len(b),3000):print('::notice title=Stock menu layout::'+str(i)+' '+b[i:i+3000])
