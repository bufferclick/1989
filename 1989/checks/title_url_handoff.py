"""Read the Android lifecycle/Intent calls on Unity's ordinary URL presentation path.
Report method names only, not dex contents. This is not a trace of a stopped engine.
"""
from pathlib import Path
import json
import re
import sys
from loguru import logger
logger.disable('androguard')
from androguard.core.dex import DEX
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stock-lab'))
from public_assets import stock_zip


def survey(apk):
    methods={};roots=[]
    with stock_zip(apk) as z:
        for name in z.namelist():
            if not re.fullmatch(r'classes(?:[2-9][0-9]*)?\.dex',name):continue
            for cls in DEX(z.read(name)).get_classes():
                if not cls.get_name().startswith('Lcom/unity3d/player/'):continue
                for m in cls.get_methods():
                    key=cls.get_name()+'->'+m.get_name()+m.get_descriptor().replace(' ','')
                    calls=[];view=False
                    for op in m.get_instructions():
                        if op.get_name().startswith('invoke-'):
                            match=re.search(r'(L[^ ;]+;->[^ (]+\(.*)',op.get_output());
                            if match:calls.append(match[1].replace(' ',''))
                        elif op.get_name().startswith('const-string') and 'android.intent.action.VIEW' in op.get_output():view=True
                    methods[key]=calls
                    if view or 'launchurl' in m.get_name().lower() or 'openurl' in m.get_name().lower():roots.append(key)
    assert roots,'No URL path identified'
    seen=set();work=[(r,0) for r in roots]
    while work:
        m,depth=work.pop(0)
        if m in seen:continue
        seen.add(m);calls=methods[m]
        names=[c.split('(')[0] for c in calls if not c.startswith(('Ljava/lang/String','Ljava/lang/StringBuilder','Ljava/lang/Integer'))]
        print('::notice title=Unity URL handoff::'+json.dumps([m,depth,names[:36]],separators=(',',':')))
        if depth<1:work.extend((c,depth+1) for c in calls if c in methods)

if __name__=='__main__':survey(Path(sys.argv[1]))
