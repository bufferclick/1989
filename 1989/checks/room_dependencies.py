"""Count the pinned scenes' asset preload references. Do not export game objects or assets."""
from collections import Counter
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wake-lab'))
from recipe import ASSET,read,select,stock_zip

def inspect(apk):
    with stock_zip(apk) as z: banks,_=select(z.read(ASSET),re.compile(r'level[01]|sharedassets0\.assets|globalgamemanagers'))
    shared=read(banks['sharedassets0.assets']);result={}
    for name in ('level0','level1','globalgamemanagers'):
        sf=read(banks[name]);rows=[];forms=Counter(o.type.name for o in sf.objects.values())
        for o in sf.objects.values():
            if o.type.name!='PreloadData':continue
            t=o.read_typetree();pp=t.get('m_Assets',[]);targets=Counter()
            for p in pp:
                i=p['m_FileID'];k=p['m_PathID']
                if 1<=i<=len(sf.externals) and sf.externals[i-1].path=='sharedassets0.assets':
                    targets[shared.objects[k].type.name if k in shared.objects else 'missing']+=1
            rows.append(dict(id=o.path_id,fields=sorted(t),references=len(pp),sharedKinds=dict(targets),
                             exactRoundtrip=o.save_typetree(t)==o.get_raw_data()))
        result[name]=dict(preload=rows,types={k:forms[k] for k in ('PreloadData','AssetBundle','ResourceManager','SceneAsset')},
                          referencesCommon=any(e.path=='sharedassets0.assets' for e in sf.externals))
    print('::notice title=Scene dependency inventory::'+json.dumps(result,separators=(',',':')))
if __name__=='__main__':inspect(Path(sys.argv[1]))
