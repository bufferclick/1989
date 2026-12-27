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
    probe=struct.pack('<f',-9876.125)
    def field(obj,path,who,op):
        node=bank.node(obj);t=obj.read_typetree(nodes=node,check_read=True);raw=obj.get_raw_data();require(encode(node,t,sf)==raw,'Cannot round-trip HUD component');d=t
        for k in path[:-1]:d=d[k]
        stock=d[path[-1]];require(type(stock)==float,'Expected a scalar HUD field');d[path[-1]]=struct.unpack('<f',probe)[0];modified=encode(node,t,sf);require(len(modified)==len(raw),'HUD field changed size')
        at=one((i for i in range(0,len(raw)-3,4) if modified[i:i+4]==probe and raw[:i]==modified[:i] and raw[i+4:]==modified[i+4:]),'No exact HUD field: '+str(path));records.append((obj.byte_start+at,who,op,stock))
    seen=set()
    for name in NAMES:
        refs=controls[name.lower()+'UsageUI'];refs=refs if isinstance(refs,list) else [refs];roots=set()
        for p in refs:
            require(p['m_FileID']==0,'External HUD control');o=sf.objects[p['m_PathID']];roots.add(o.path_id if o.type.name=='GameObject' else o.read().m_GameObject.m_PathID)
        # Do not multiply a descendant's scale a second time. Main & Use have several
        # mutually exclusive gameplay objects operated by the same stock setting.
        paths={g:level.path(g) for g in roots};roots={g for g,p in paths.items() if not any(p.startswith(q+'/') for q in paths.values())};require(roots,'Empty control family')
        for g in roots:
            tr=bank.tr[g];require(tr.type.name=='RectTransform','Non-UI control')
            for axis in 'xy':
                field(tr,['m_LocalScale',axis],name,'scale')
                for key,op in [('m_AnchorMin',axis),('m_AnchorMax',axis),('m_Pivot','center'),('m_AnchoredPosition','zero')]:field(tr,[key,axis],name,op)
        for g in level.names:
            path=level.path(g)
            if not any(path==paths[r] or path.startswith(paths[r]+'/') for r in roots):continue
            for part in sf.objects[g].read_typetree()['m_Component']:
                obj=sf.objects[part['component']['m_PathID']];k=level.script(obj)[1] if obj.type.name=='MonoBehaviour' else ''
                if k not in ('UnityEngine.UI.Image','UnityEngine.UI.Text','TMPro.TextMeshProUGUI'):continue
                require(obj.path_id not in seen,'Overlapping control families');seen.add(obj.path_id);field(obj,['m_Color','a'],name,'alpha')
                if k=='TMPro.TextMeshProUGUI':field(obj,['m_fontColor','a'],name,'alpha')
    ops=sorted((at,4,struct.pack('<f',base)) for at,_,_,base in records)
    # These reserved scalars must NOT land in the navigation or persistence components.
    for o in (button,control):require(not any(at<o.byte_start+o.byte_size and at+4>o.byte_start for at,_,_ in ops),'Stock control path is not editable')
    from live_page import build
    from splices import compose,retained_interval
    page=build(bank,level,button)
    return compose(len(body),ops,page),[(retained_interval(at,4,page),name,op,stock) for at,name,op,stock in records]
