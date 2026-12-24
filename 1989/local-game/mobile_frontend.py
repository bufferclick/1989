"""Locate authored mobile startup presentation and restart UI. Read public scene data only.
No executable patches, game input or private save access; names alone are not runtime proof.
"""
from pathlib import Path
import json,re,sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'intro-lab')]
from survey import Level, ASSET, stock_zip, select, read

def report(title,data):print('::notice title='+title+'::'+json.dumps(data,separators=(',',':'))[:11000],flush=True)
def inspect(apk):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);game=Level(z,raw);data,_=select(raw,re.compile(r'level0|globalgamemanagers'))
        report('Startup media names',[n for n in z.namelist() if re.search('logo|splash|credit|\\.(mp4|webm|ogv)$',n,re.I)][:100])
    def scan(sf,gameplay):
        objs=sf.objects;names={o.path_id:o.peek_name() for o in objs.values() if o.type.name=='GameObject'};tr={};parent={}
        for o in objs.values():
            if o.type.name in ('Transform','RectTransform'):
                t=o.read();tr[o.path_id]=t.m_GameObject.m_PathID;parent[t.m_GameObject.m_PathID]=t.m_Father.m_PathID
        def path(i):
            out=[]
            while i in names and len(out)<50:out.insert(0,names[i]);i=tr.get(parent.get(i))
            return '/'.join(out)
        front=[(i,path(i)) for i in names if re.search(r'credit|logo|dvlop|omgi|splash|restart|replay|confirm|intro|skip',names[i],re.I)];report(('Game' if gameplay else 'Title')+' presentation objects',front[:100]);targets=[]
        for o in objs.values():
            if o.type.name!='MonoBehaviour':continue
            h=o.parse_monobehaviour_head();go=h.m_GameObject.m_PathID;pn=path(go)
            try:kind=game.script(o)[1]
            except (KeyError,AttributeError):continue
            if not gameplay and (re.search('intro|cred|splash|logo|start|menu',kind,re.I) or re.search('logo|splash|dvlop|omgi|credit',pn,re.I)) and not kind.startswith(('Unity','TMPro')):
                try:fields=game.typed(o)
                except Exception:fields={}
                targets.append([pn,kind,[k for k in fields if re.search('intro|cred|splash|start|anim|log[oa]|timer|time|dvlo|omgi|menu',k,re.I)][:50]])
            if kind=='UnityEngine.UI.Button' and re.search('SettingsOpened|Restart|replay|yes|confirm|skip|sure',pn,re.I):
                try:events=game.typed(o)['m_OnClick']['m_PersistentCalls']['m_Calls']
                except Exception:continue
                for ev in events:
                    to=objs.get(ev['m_Target']['m_PathID']);target=to.parse_monobehaviour_head().m_GameObject.m_PathID if to and to.type.name=='MonoBehaviour' else None
                    targets.append([pn,path(target) if target else path(ev['m_Target']['m_PathID']),ev['m_MethodName'],ev['m_Mode']])
        report(('Game' if gameplay else 'Title')+' event targets',targets[:100])
    for o in read(data['globalgamemanagers']).objects.values():
        if o.type.name=='PlayerSettings':
            t=o.read_typetree();logos=t['m_SplashScreenLogos'];report('Boot playlist',[(r,game.scripts.objects[r['logo']['m_PathID']].peek_name()) for r in logos]);report('Boot externals',[str(v.path) for v in o.assets_file.externals]);report('Boot splash fields',{k:(len(v) if isinstance(v,list) else v) for k,v in t.items() if re.search('splash',k,re.I) and not isinstance(v,dict)})
        if o.type.name=='BuildSettings':report('Scene order',o.read_typetree().get('scenes'))
    scan(game.sf,True);scan(read(data['level0']),False)
if __name__=='__main__':inspect(Path(sys.argv[1]))
