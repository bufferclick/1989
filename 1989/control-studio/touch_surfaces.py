"""Read the stock camera input surface, HUD canvases and pointer/axis consumers.
Inspect serialized UI metadata only; no game binaries, textures or code in output.
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'intro-lab'))
from survey import Level
from recipe import ASSET, stock_zip


def inspect(level):
    for o in level.sf.objects.values():
        if o.type.name != 'MonoBehaviour': continue
        asm, name = level.script(o)
        go = o.parse_monobehaviour_head().m_GameObject.m_PathID
        path = level.path(go)
        scaler = name.endswith('CanvasScaler') and (path.endswith(('JoystickParent','CrouchButtonParent','MainUIElements','SettingsOpened')))
        if not (scaler or (asm=='Assembly-CSharp' and re.search(r'touch|joystick|camera|look|input|playercontrol|rotat|controller|control.*player',name,re.I))):continue
        v = level.typed(o)
        fields = {k:x for k,x in v.items() if k not in ('m_Script','m_GameObject','m_Name','m_ObjectHideFlags') and not isinstance(x,list)}
        print('::notice title=Gameplay input component::'+json.dumps([path,name,fields],separators=(',',':'))[:2800],flush=True)

if __name__=='__main__':
    with stock_zip(Path(sys.argv[1])) as z:inspect(Level(z,z.read(ASSET)))
