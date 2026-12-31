"""Check the actual installed title's startup Image against the pinned stock schema.
This compares serialized initial conditions, NOT a runtime colour or Play response.
"""
import re
import zipfile
from pathlib import Path
import sys


def scene(apk):
    from recipe import ASSET, read, select
    with zipfile.ZipFile(apk) as z:
        banks, _ = select(z.read(ASSET), re.compile('level0'))
    return read(banks['level0'])


def expected_images(stock, *, previous_clear=False):
    from recipe import ASSET, stock_zip
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'intro-lab'))
    from survey import Level
    from markers import encode
    original = scene(stock)
    with stock_zip(stock) as z:
        level = Level(z,z.read(ASSET))
    # IDs and the Image type come from the independent stock transition survey.
    manager, image = original.objects[4240], original.objects[4817]
    assert level.script(manager)[1]=='MainMenu' and level.script(image)[1]=='UnityEngine.UI.Image'
    assert level.typed(manager)['BlackFade']=={'m_FileID':0,'m_PathID':image.path_id}
    v=level.typed(image); assert v['m_GameObject']=={'m_FileID':0,'m_PathID':887} and original.objects[887].peek_name()=='BlackFade'
    assert v['m_Color']==dict(r=0.,g=0.,b=0.,a=1.) and not v['m_RaycastTarget'] and v['m_Enabled']
    n=level.node(image); opaque=image.get_raw_data(); assert encode(n,v,original)==opaque
    v['m_Color']['a']=0.; clear=encode(n,v,original); assert clear!=opaque
    # 26.22 already shipped the transparent initial fade.
    return {'before':clear if previous_clear else opaque,'after':clear}


def installed_alpha(apk, label, expected):
    s=scene(apk); im=s.objects[4817]
    assert s.objects[887].peek_name()=='BlackFade' and im.parse_monobehaviour_head().m_GameObject.m_PathID==887
    assert im.get_raw_data()==expected[label], 'Installed MainMenu.BlackFade differs from the expected entry state'
    return 0. if expected[label]==expected['after'] else 1.
