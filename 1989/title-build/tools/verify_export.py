"""Independently read the installed-copy input's *exported scene*. Not a render check."""
import re
from pathlib import Path
import sys
import zipfile
from scene import PRE, POST, read, one, require
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'stock-lab'))
from plain_scenes import select

def verify(apk,expected):
    with zipfile.ZipFile(apk) as z:
        banks,_=select(z.read('assets/bin/Data/data.unity3d'), re.compile('level0'))
    sf=read(banks['level0']); objs=sf.objects
    def node(name):return [o for o in objs.values() if o.type.name=='GameObject' and o.peek_name()==name]
    def component(go,kind):return one((o for c in go.read_typetree()['m_Component'] if (o:=objs[c['component']['m_PathID']]).type.name==kind),kind)
    def text(o):
        b=o.get_raw_data();n=int.from_bytes(b[88:92],'little');require(n<1024,'Invalid label length');return b[92:92+n].decode()
    legacy=one(node('LegacyText'),'legacy');require(text(component(legacy,'MonoBehaviour'))=='LEGACY','Original text missing')
    items=node('RotoSubtitle');require(len(items)==int(expected is not None),'Incorrect number of added labels')
    if expected is None:return {'label':None,'existing':'LEGACY'}
    new=items[0];rt=component(new,'RectTransform');oldrt=component(legacy,'RectTransform');require(rt.read().m_Father.m_PathID==oldrt.read().m_Father.m_PathID,'Not a sibling of original title')
    got=text(component(new,'MonoBehaviour'));require(got==PRE.decode()+expected+POST.decode(),'Different authored text in signed output')
    parent=objs[rt.read().m_Father.m_PathID].read();require(rt.path_id in [p.m_PathID for p in parent.m_Children],'Child missing from layout')
    return {'label':expected,'existing':'LEGACY','parent':objs[parent.m_GameObject.m_PathID].peek_name(),'type':'RotoSubtitle'}
