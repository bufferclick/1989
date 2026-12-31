"""Read the stock camera input surface, HUD canvases and pointer/axis consumers.
Inspect serialized UI metadata only; no game binaries, textures or code in output.
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'intro-lab'))
from survey import Level
from recipe import ASSET, stock_zip


def inspect(level):
    summary = {}
    for o in level.sf.objects.values():
        if o.type.name != 'MonoBehaviour': continue
        asm, name = level.script(o)
        go = o.parse_monobehaviour_head().m_GameObject.m_PathID
        path = level.path(go)
        scaler = name.endswith('CanvasScaler') and (path.endswith(('JoystickParent','CrouchButtonParent','MainUIElements','SettingsOpened')))
        if not (asm=='Assembly-CSharp' and ('Player' in path or re.search(r'touch|joystick|look|input',name,re.I))):continue
        if name in summary:continue
        v = level.typed(o)
        fields = [k for k in v if re.search(r'look|touch|camera|joystick|sensitiv|pointer|delta|horizontal|vertical|exclude|drag|screen|finger',k,re.I)]
        if fields:summary[name]=[path,fields]
    print('::notice title=Player input fields::'+json.dumps(summary,separators=(',',':'))[:12000],flush=True)

if __name__=='__main__':
    with stock_zip(Path(sys.argv[1])) as z:inspect(Level(z,z.read(ASSET)))
