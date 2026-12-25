"""Bind the six real level1 control families, not six Android hit-box overlays.
Only the first-party recipe knows these fields. Imported packs select the editor;
they cannot provide offsets, callback names, intent targets or executable members.
"""
import copy, struct
from selector import Bank
from markers import child,element,empty,encode
from recipe import one,require,read
from scene import ref,apply_edits
from splices import compose

NAMES=('Main','Drop','Crouch','Use','Joystick','Settings')
URI='roto1989://app.buffer.n1989.player/controls?profile=global&pad='.ljust(190,'0')

def author(level,body):
    bank=Bank(read(body),level);sf=bank.sf;control=sf.objects[26978]
    require(level.script(control)[1]=='ControlsAndShit','Different positioning component')
    controls=level.typed(control);records=[]
    # Replace only the navigation that previously opened Controls Management. Every
    # gameplay Button, HeldUI, raycast target and joystick listener is left alone.
    panel=bank.named('UI_Elements/ControlsManagement').read().m_GameObject.m_PathID
    def opens(o):
        if o.type.name!='MonoBehaviour' or level.script(o)[1]!='UnityEngine.UI.Button':return False
        return any(c['m_MethodName']=='SetActive' and c['m_Target']==ref(panel) and c['m_Arguments']['m_BoolArgument'] for c in level.typed(o)['m_OnClick']['m_PersistentCalls']['m_Calls'])
    button=one((o for o in sf.objects.values() if opens(o)),'Controls Positioning button')
    v=bank.existing(button.path_id);calls=v['m_OnClick']['m_PersistentCalls']['m_Calls'];bindings=element(child(child(child(bank.node(button),'m_OnClick'),'m_PersistentCalls'),'m_Calls'))
    call=empty(bindings);call.update(m_TargetAssemblyTypeName='UnityEngine.Application, UnityEngine.CoreModule',m_MethodName='OpenURL',m_Mode=5,m_CallState=2);call['m_Arguments']['m_StringArgument']=URI;calls[:]=[call]
    nav_edits=bank.finish();written=read(bytes(apply_edits(body,nav_edits)));obj=written.objects[button.path_id];raw=obj.get_raw_data();require(raw.count(URI.encode())==1,'No unique editor link');link=obj.byte_start+raw.index(URI.encode())
    probe=struct.pack('<f',-9876.125)
    def field(obj,path,who,op):
        node=bank.node(obj);t=obj.read_typetree(nodes=node,check_read=True);raw=obj.get_raw_data();require(encode(node,t,sf)==raw,'Cannot round-trip HUD component');d=t
        for k in path[:-1]:d=d[k]
        stock=d[path[-1]];require(type(stock)==float,'Expected a scalar HUD field');d[path[-1]]=struct.unpack('<f',probe)[0];modified=encode(node,t,sf);require(len(modified)==len(raw),'HUD field changed size')
        at=one((i for i in range(0,len(raw)-3,4) if modified[i:i+4]==probe and raw[:i]==modified[:i] and raw[i+4:]==modified[i+4:]),'No exact HUD field: '+str(path));o=written.objects[obj.path_id];require(o.get_raw_data()==raw,'Moved HUD body changed');records.append((o.byte_start+at,who,op,stock))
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
    # Disable only the stock position writer for explicitly placed layouts, never delete
    # the user's saved stock coordinates. Re-signing with the mod off restores its reader.
    t=level.typed(control);raw=control.get_raw_data();node=level.node(control);require(t['m_Enabled']==1 and encode(node,t,sf)==raw,'Unexpected controls writer');t['m_Enabled']=0;other=encode(node,t,sf);idx=one((i for i,(a,b) in enumerate(zip(raw,other)) if a!=b),'Controls enable flag');require(raw[idx]==1 and other[idx]==0,'Unexpected control enable flag');flag=written.objects[control.path_id].byte_start+idx
    ops=[(a,4,struct.pack('<f',v)) for a,_,_,v in records]+[(flag,1,b'\x01')];edits=compose(len(body),nav_edits,sorted(ops));return edits,records,link,flag
