"""Which camera actually renders the bed view? Inspect its serialized settings
and attached post-processing components before changing the opening's workload.
"""
import json,sys
from pathlib import Path
from survey import Level
from recipe import ASSET,stock_zip


def inspect(apk):
    with stock_zip(apk) as z:level=Level(z,z.read(ASSET))
    for o in level.sf.objects.values():
        if o.type.name!='Camera':continue
        go=o.read().m_GameObject.m_PathID;path=level.path(go)
        if not ('Player' in path or 'Bed' in path):continue
        v=o.read_typetree();components=[]
        for row in level.sf.objects[go].read_typetree()['m_Component']:
            c=level.sf.objects[row['component']['m_PathID']];comp=level.script(c)[1] if c.type.name=='MonoBehaviour' else c.type.name;components.append(comp)
        params={k:value for k,value in v.items() if k in ('m_CullingMask','m_TargetTexture','m_RenderingPath','m_TargetDisplay','field of view','near clip plane','far clip plane','m_AllowDynamicResolution','m_AllowHDR','m_HDR','m_AllowMSAA','m_OcclusionCulling','m_Depth','m_ClearFlags')}
        print('::notice title=Stock player camera::'+json.dumps([o.path_id,path,components,params],separators=(',',':')),flush=True)
if __name__=='__main__':inspect(Path(sys.argv[1]))
