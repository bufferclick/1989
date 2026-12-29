"""Bind the six real level1 control families, not six Android hit-box overlays.
Only the first-party recipe knows these fields. Imported packs select the editor;
they cannot provide offsets, callback names, intent targets or executable members.
"""
import struct
from selector import Bank
from markers import encode
from recipe import one,require,read
from scene import ref

NAMES=('Main','Drop','Crouch','Use','Joystick','Settings')

def author(level,body):
    bank=Bank(read(body),level);sf=bank.sf;control=sf.objects[26978]
    require(level.script(control)[1]=='ControlsAndShit','Different positioning component')
    controls=level.typed(control);records=[]
    # Preserve the real Pause -> Controls Positioning button, ALL its listeners and
    # the game-owned preference writer. Appearance presets are separate build defaults.
    panel=bank.named('UI_Elements/ControlsManagement').read().m_GameObject.m_PathID
    def opens(o):
        if o.type.name!='MonoBehaviour' or level.script(o)[1]!='UnityEngine.UI.Button':return False
        return any(c['m_MethodName']=='SetActive' and c['m_Target']==ref(panel) and c['m_Arguments']['m_BoolArgument'] for c in level.typed(o)['m_OnClick']['m_PersistentCalls']['m_Calls'])
    button=one((o for o in sf.objects.values() if opens(o)),'Controls Positioning button')
    require(controls['m_Enabled']==1,'Stock position writer is unavailable')
    families={}
    for name in NAMES:
        refs=controls[name.lower()+'UsageUI'];refs=refs if isinstance(refs,list) else [refs];roots=set()
        for p in refs:
            require(p['m_FileID']==0,'External HUD control');o=sf.objects[p['m_PathID']];roots.add(o.path_id if o.type.name=='GameObject' else o.read().m_GameObject.m_PathID)
        # Do not multiply a descendant's scale a second time. Main & Use have several
        # mutually exclusive gameplay objects operated by the same stock setting.
        paths={g:level.path(g) for g in roots};roots={g for g,p in paths.items() if not any(p.startswith(q+'/') for q in paths.values())};require(roots,'Empty control family')
        families[name]=roots
    from runtime_layout import build
    return build(bank,level,button,families),[]
