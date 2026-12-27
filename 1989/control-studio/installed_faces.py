"""Bind the six visible Unity selector faces to their *original* gameplay art
and CustomizeUI callbacks. Inspect the game pulled back from Android, not a recipe.
"""
import sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'intro-lab'))
from survey import Level
from recipe import ASSET

ROOT='UI_Elements/ControlsManagement/'
STOCK={'Hand':[('sprite',2,2124)],'StandCrouch':[('sprite',2,2101)],'Drop':[('text','DROP',3,845,4)],'UseShoot':[('text','USE',3,845,0)],'Joystick':[('sprite',2,2119),('sprite',2,2127)],'Settings':[('sprite',2,2120)]}


def read(path,patched):
    with zipfile.ZipFile(path) as z:level=Level(z,z.read(ASSET))
    prefix=ROOT+('Better Controls • live placement/' if patched else '')+'ButtonSelect_';result={}
    for go in level.names:
        name=level.path(go)
        if not name.startswith(prefix):continue
        key,*child=name[len(prefix):].split('/')
        if key not in STOCK or child and child!=['Live '+key]:continue
        row=result.setdefault(key,{'faces':[]});parts=level.sf.objects[go].read_typetree()['m_Component']
        for part in parts:
            o=level.sf.objects[part['component']['m_PathID']]
            if o.type.name!='MonoBehaviour':continue
            kind=level.script(o)[1]
            if not child and kind=='UnityEngine.UI.Button':
                calls=level.typed(o)['m_OnClick']['m_PersistentCalls']['m_Calls'];binding,=[c for c in calls if c['m_MethodName']=='CustomizeUI'];assert binding['m_Target']['m_PathID']!=0;row['binding']=binding
            if child and kind in ('UnityEngine.UI.Image','TMPro.TextMeshProUGUI'):
                t=level.typed(o);assert not t['m_RaycastTarget']
                if kind=='UnityEngine.UI.Image':s=t['m_Sprite'];row['faces'].append(('sprite',s['m_FileID'],s['m_PathID']))
                else:s=t['m_fontAsset'];row['faces'].append(('text',t['m_text'],s['m_FileID'],s['m_PathID'],t['m_fontStyle']))
    return result


def check(original,installed):
    before=read(original,False);after=read(installed,True);assert set(before)==set(after)==set(STOCK)
    for key,expected in STOCK.items():
        assert after[key]['binding']==before[key]['binding'] and sorted(after[key]['faces'])==sorted(expected),(key,after[key])
    return sorted(after)
