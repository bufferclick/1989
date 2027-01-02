"""Author two scene-local clock signals. No code loading, game script edits or camera retiming.

The signal is a non-rendering child with an auto-playing one-shot Animation. Its event
sets a non-interactive Slider's public value; the serialized value-change UnityEvent
calls the engine's timeScale setter. No callback name or asset path comes from a pack.
Both component classes already ship in this particular player. A test-only second
clip can report elapsed *scaled* seconds via logcat; the shipping recipe omits it.
"""
import struct
from survey import Level
from recipe import require, one
from scene import ref, align, apply_edits, read, u32
from UnityPy.helpers.Tpk import get_typetree_node
from UnityPy.helpers.TypeTreeHelper import write_typetree
from UnityPy.streams import EndianBinaryWriter

SCENE = 'level1'
ENTER = 'GameManager/Days'
DAY = 'UI_Elements/DaysUITexts/Day1Text'
CONTROL = 'UI_Elements/MainUIElements'
TIME = 'UnityEngine.Time, UnityEngine.CoreModule'
DEBUG = 'UnityEngine.Debug, UnityEngine.CoreModule'
GAME_OBJECT = 'UnityEngine.GameObject, UnityEngine.CoreModule'


def empty(node):
    if node.m_Type == 'string': return ''
    if node.m_Children and node.m_Children[0].m_Type == 'Array': return []
    if node.m_Children: return {c.m_Name: empty(c) for c in node.m_Children}
    return 0


def child(node, name):
    return next(k for k in node.m_Children if k.m_Name == name)


def element(node):
    return node.m_Children[0].m_Children[1]


def encode(node, tree, sf):
    w = EndianBinaryWriter(endian='<'); write_typetree(tree, node, w, sf); return w.bytes


def pulse_clip(sf, schedule, name):
    return event_clip(sf, [(tm,'set_value',{'floatParameter':value}) for tm,value in schedule], name)


def event_clip(sf, schedule, name):
    node = get_typetree_node(74, sf.version)
    clip = empty(node)
    clip.update(m_Name=name, m_Legacy=True, m_SampleRate=60., m_WrapMode=1)
    # A constant position curve gives this clip a real duration and targets only its own empty child.
    pos_node = element(child(node, 'm_PositionCurves'))
    curve = empty(pos_node); keys = element(child(child(pos_node, 'curve'), 'm_Curve'))
    for tm in (0., schedule[-1][0]+.1):
        key = empty(keys); key['time'] = tm; curve['curve']['m_Curve'].append(key)
    curve['curve'].update(m_PreInfinity=2, m_PostInfinity=2, m_RotationOrder=4)
    clip['m_PositionCurves'] = [curve]
    for tm, method, args in schedule:
        event = empty(element(child(node, 'm_Events')))
        event.update(time=tm, functionName=method, **args)
        clip['m_Events'].append(event)
    return encode(node, clip, sf)


class Append:
    """Append rows/bodies in a v22 stripped bank without reserializing unrelated objects."""
    def __init__(self, sf):
        self.sf = sf; self.next = max(sf.objects)+1; self.bodies = {}; self.new_types = []; self.new_scripts = []

    def reserve(self, n):
        start=self.next; self.next+=n; return range(start, start+n)

    def put(self, i, proto, body):
        assert i not in self.bodies
        self.bodies[i] = (proto.type_id, body)

    def native_type(self, source):
        typ = source.serialized_type
        require(typ.class_id == 74 and typ.script_type_index == -1 and not self.sf._enable_type_tree,
                'Expected an ordinary native legacy clip type')
        for i, other in enumerate(self.sf.types+self.new_types):
            if other.class_id == typ.class_id:
                require(other.old_type_hash == typ.old_type_hash, 'Different clip layout'); return i
        self.new_types.append(typ)
        return len(self.sf.types) + len(self.new_types) - 1

    def finish(self):
        sf=self.sf; h=sf.header; bank=sf.reader.bytes; objs=sf.objects
        require((h.version,h.endian,h.file_size)==(22,'<',len(bank)), 'Unexpected serialized bank')
        def row(i, p, n, typ): return struct.pack('<qqIi',i,p,n,typ)
        table=b''.join(row(i,o.byte_start-h.data_offset,o.byte_size,o.type_id) for i,o in objs.items())
        start=bank.find(table,48,h.data_offset); require(start>=52, 'Object table mismatch')
        count=one((k for k in range(start-7,start-3) if bank[k:k+4]==u32(len(objs)) and not any(bank[k+4:start])), 'Object count mismatch')
        tail=bytearray(); rows=bytearray(); ops=[]
        for i,(typ,b) in sorted(self.bodies.items()):
            tail.extend(bytes(-(len(bank)+len(tail)-h.data_offset)%8)); at=len(bank)+len(tail)-h.data_offset
            entry=row(i,at,len(b),typ); tail+=b
            if i in objs:
                require(typ==objs[i].type_id,'Changed parent type')
                ops.append((start+24*list(objs).index(i)+8,12,entry[8:20]))
            else: rows+=entry
        tail.extend(bytes(-(len(bank)+len(tail)-h.data_offset)%8)); extra=len(rows)
        # Keep the little-endian type table, aligned object rows, and 16-byte data start valid.
        # The clip lives in level1 too: no edits spill into level0's title window or another bank.
        types=EndianBinaryWriter(endian='<')
        for typ in sf.types: typ.write(sf,types,False)
        at=count-len(types.bytes)-4
        require(at>=48 and bank[at:count]==u32(len(sf.types))+types.bytes, 'Type table mismatch')
        added=EndianBinaryWriter(endian='<')
        for typ in self.new_types: typ.write(sf,added,False)
        prefix=added.bytes+u32(len(objs)+extra//24); prefix+=bytes(-(count+len(prefix))%4)
        # New first-party UI relays may reuse a MonoScript already compiled into
        # the other stock scene. Append its remapped reference after existing ones.
        script_extra=b''.join(struct.pack('<iq',file,idx) for file,idx in self.new_scripts)
        script_at=start+len(table)
        if script_extra:
            old=b''.join(struct.pack('<iq',v.local_serialized_file_index,v.local_identifier_in_file) for v in sf.script_types)
            require(bank[script_at:script_at+4+len(old)]==u32(len(sf.script_types))+old,'Unexpected scene script table')
            ops.append((script_at+4+len(old),0,script_extra))
        meta_delta=len(prefix)-(start-count)+extra+len(script_extra); data_delta=align(h.data_offset+meta_delta,16)-h.data_offset
        ops += [(20,20,struct.pack('>IQQ',h.metadata_size+meta_delta,len(bank)+data_delta+len(tail),h.data_offset+data_delta)),
                (at,4,u32(len(sf.types)+len(self.new_types))), (count,start-count,prefix),
                (script_at,4,bytes(rows)+u32(len(sf.script_types)+len(self.new_scripts))),(len(bank),0,bytes(tail))]
        if data_delta!=meta_delta:ops.append((h.data_offset,0,bytes(data_delta-meta_delta)))
        new=read(bytes(apply_edits(bank,ops)))
        require(len(new.objects)==len(objs)+extra//24 and all(new.objects[i].get_raw_data()==b for i,(_,b) in self.bodies.items()), 'Invalid appended objects')
        return sorted(ops)


def make_markers(z, raw, restore=1., diagnostics=False, observer_only=False, paced=True, multiplier=20., catchup=2, light_bed=True):
    require(0. < multiplier <= 20. and catchup in (2,3), 'Unexpected intro clock budget')
    require(restore in (.5,1.,2.,4.) and (not observer_only or diagnostics), 'Unknown clock/observer mode')
    # 20x with the stock fixed step can demand ~1,500 physics ticks per real second.
    # Keep roughly the stock real-time tick budget only during the bed intro.
    from recipe import select
    import re
    settings,_=select(raw,re.compile('globalgamemanagers'));cfg=read(settings['globalgamemanagers'])
    clock=one((o.read_typetree() for o in cfg.objects.values() if o.type.name=='TimeManager'),'stock clock')
    step=clock['Fixed Timestep'];maximum=clock['Maximum Allowed Timestep'];particle=clock['Maximum Particle Timestep']
    require(abs(step-.01333)<1e-7 and maximum>=step and particle>0,'Unexpected stock timing')
    level=Level(z,raw); sf=level.sf; shared=level.shared
    scene=Append(sf)
    if light_bed and not observer_only:
        from bed_view import apply
        apply(level,scene)
    proto={kind:next(o for o in sf.objects.values() if o.type.name==kind) for kind in ('GameObject','RectTransform','Animation')}
    slider=sf.objects[27883]; require(level.script(slider)==('UnityEngine.UI','UnityEngine.UI.Slider'), 'Missing public signal receiver')
    sn=level.node(slider); sn_ref=level.typed(slider)['m_Script']
    clip_type=scene.native_type(next(o for o in shared.objects.values() if o.type.name=='AnimationClip'))
    def clip(name,schedule):
        i,=scene.reserve(1); scene.bodies[i]=(clip_type,pulse_clip(sf,schedule,name)); return ref(i)
    signal=clip('1989 intro edge',[(.001,0.),(.008,1.)]); parents={}
    # The restoring child is initially disarmed, independently from its parent HUD. Arm at
    # entry and disarm immediately after handoff; ordinary pause/resume or HUD toggles later
    # must not write the game clock. A same-scene day-one restart can arm it again.
    phase_ids={name:tuple(scene.reserve(4)) for name in ('loaded','day','control')}
    restore_go=phase_ids['control'][0]
    def marker(parent, name, clip_ref, speed=None, log=None, phase=None):
        go,tr,anim,relay=phase_ids[phase] if phase else scene.reserve(4)
        host=one((i for i in level.names if level.path(i)==parent),parent); rt=level.tr[host]
        p=parents.setdefault(rt.path_id,rt.read_typetree()); p['m_Children'].append(ref(tr))
        def add(i,kind,**fields):
            template=proto[kind];node=get_typetree_node(template.class_id,sf.version);tree=empty(node);tree.update(fields);scene.put(i,template,encode(node,tree,sf))
        add(go,'GameObject',m_Component=[{'component':ref(j)} for j in (tr,anim,relay)],m_Name=name,m_IsActive=phase!='control')
        add(tr,'RectTransform',m_GameObject=ref(go),m_Father=ref(rt.path_id),m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalScale=dict(x=1.,y=1.,z=1.))
        add(anim,'Animation',m_GameObject=ref(go),m_Enabled=1,m_Animation=clip_ref,m_Animations=[clip_ref],m_PlayAutomatically=True,m_WrapMode=1,m_CullingType=0)
        s=empty(sn); s.update(m_GameObject=ref(go),m_Enabled=1,m_Script=sn_ref,m_MaxValue=1.)
        # No selectable navigation, graphics, raycast surface, input handles or target graphic.
        calls=s['m_OnValueChanged']['m_PersistentCalls']['m_Calls']; cn=element(child(child(child(sn,'m_OnValueChanged'),'m_PersistentCalls'),'m_Calls'))
        def call(typ,method,mode,arg,val,target=0):
            c=empty(cn);c.update(m_Target=ref(target),m_TargetAssemblyTypeName=typ,m_MethodName=method,m_Mode=mode,m_CallState=2);c['m_Arguments'][arg]=val;calls.append(c)
        if speed is not None:
            if paced:
                # Bound catch-up on a slow frame instead of paying for 20x as many
                # physics/particle updates. All three limits are scoped to the intro.
                fixed=max(step,1./60)*multiplier
                call(TIME,'set_maximumDeltaTime',4,'m_FloatArgument',maximum if phase=='control' else fixed*catchup)
                call(TIME,'set_fixedDeltaTime',4,'m_FloatArgument',step if phase=='control' else fixed)
                call(TIME,'set_maximumParticleDeltaTime',4,'m_FloatArgument',particle if phase=='control' else particle*multiplier)
            call(TIME,'set_timeScale',4,'m_FloatArgument',speed)
        if log is not None:call(DEBUG,'Log',5,'m_StringArgument','1989 intro: '+log)
        if phase:call(GAME_OBJECT,'SetActive',6,'m_BoolArgument',phase!='control',restore_go)
        scene.put(relay,slider,encode(sn,s,sf))
    for parent,label,value in [(ENTER,'loaded',multiplier),(DAY,'day',multiplier),(CONTROL,'control',restore)]:
        marker(parent,'1989 '+label,signal,None if observer_only else value,label,phase=label)
    if diagnostics:
        # These read elapsed scaled time without setting the clock (and are never shipped).
        for parent,label,step in [(ENTER,'load tick',4.),(CONTROL,'control tick',2.)]:
            tick=clip('1989 '+label,[(.05,1.),(.05+step,0.),(.05+2*step,1.)]);marker(parent,'1989 '+label,tick,log=label)
    for i,t in parents.items():
        o=sf.objects[i];scene.put(i,o,o.save_typetree(t))
    return {SCENE:scene.finish()}
