"""Add a UI label to an exact plain Mobile 1.3.3 level0. No game code changes.

Return sparse insertions/field updates, not the level. All old object bodies stay
byte-identical. Only the parent RectTransform gets a new child; the four new
objects have new local IDs. The last object reserves room for a short UTF-8 field.
"""
import base64
import struct
from UnityPy import Environment
from UnityPy.streams import EndianBinaryReader
from UnityPy.files.SerializedFile import SerializedFile

MARK = b'X' * 32
PRE = b'<align=center><size=38><color=#ffffff>'
POST = b'</color></size></align>'

def require(ok, why):
    if not ok:
        raise ValueError(why)

def one(seq, why):
    a = list(seq)
    require(len(a) == 1, why)
    return a[0]

def u32(n): return struct.pack('<I', n)
def align(n, k): return (n + k - 1) // k * k
def read(b): return SerializedFile(EndianBinaryReader(b), parent=Environment(), name='level0')
def ref(i): return {'m_FileID': 0, 'm_PathID': i}

def apply_edits(src, edits):
    pos = 0; out = bytearray()
    for at, removed, inserted in sorted(edits):
        require(pos <= at <= at + removed <= len(src), 'Overlapping scene edits')
        out += src[pos:at] + inserted; pos = at + removed
    out += src[pos:]
    return out

def make(bank):
    sf = read(bank); h = sf.header; objs = sf.objects
    require((h.version, h.endian, h.file_size) == (22, '<', len(bank)), 'Unexpected serialized scene layout')
    rects = {k: o.read_typetree() for k, o in objs.items() if o.type.name == 'RectTransform'}
    def path(i):
        p = []
        while i in rects and len(p) < 30:
            t = rects[i]; p.insert(0, objs[t['m_GameObject']['m_PathID']].peek_name()); i = t['m_Father']['m_PathID']
        return '/'.join(p)
    def named(p): return one((i for i in rects if path(i) == p), p)
    rect_id = named('UI/FirstPart/LegacyText'); parent_id = rects[rect_id]['m_Father']['m_PathID']
    src_go = objs[rects[rect_id]['m_GameObject']['m_PathID']]; go = src_go.read_typetree()
    def components(g): return [objs[c['component']['m_PathID']] for c in g['m_Component']]
    bytype = {o.type.name: o for o in components(go)}
    require(len(components(go)) == 3 and set(bytype) == {'RectTransform','CanvasRenderer','MonoBehaviour'}, 'Expected plain title node')
    # Use a known mixed-case menu TMP style, rather than LEGACY's lowercase style.
    sample_rect = rects[named('UI/SecondPart/ChasesSlider/TextOption')]
    sample_go = objs[sample_rect['m_GameObject']['m_PathID']].read_typetree(); source_text = b'Chase Music (default)'
    template = one((o for o in components(sample_go) if o.type.name == 'MonoBehaviour' and
                    o.get_raw_data()[88:92+len(source_text)] == u32(len(source_text)) + source_text), 'Mixed-case TMP template missing')
    raw = template.get_raw_data(); legacy = bytype['MonoBehaviour'].get_raw_data()
    require(legacy[88:98] == u32(6) + b'LEGACY' and raw[16:28] == legacy[16:28], 'TMP type/field witness mismatch')
    new_go, new_rect, new_canvas, new_label = range(max(objs)+1, max(objs)+5)
    repl = {bytype[k].path_id: v for k,v in [('RectTransform',new_rect),('CanvasRenderer',new_canvas),('MonoBehaviour',new_label)]}
    go['m_Name'] = 'RotoSubtitle'; go['m_IsActive'] = True
    for component in go['m_Component']:
        component['component'] = ref(repl[component['component']['m_PathID']])
    rect = rects[rect_id]; require(not rect['m_Children'], 'Unexpected title children'); rect['m_GameObject'] = ref(new_go)
    rect['m_LocalRotation'] = dict(x=0., y=0., z=0., w=1.); rect['m_LocalScale'] = dict(x=1.,y=1.,z=1.)
    # Same centre anchor as GrannyText; lower than the original script label.
    rect['m_AnchoredPosition'] = dict(x=475.,y=-27.); rect['m_SizeDelta'] = dict(x=590.,y=75.)
    canvas = bytype['CanvasRenderer'].read_typetree(); canvas['m_GameObject'] = ref(new_go)
    parent = rects[parent_id]; parent['m_Children'].append(ref(new_rect))
    text = PRE + MARK + POST; end = align(92+len(source_text), 4)
    tmp = bytearray(raw[:88] + u32(len(text)) + text + bytes(-len(text)%4) + raw[end:]); struct.pack_into('<iq', tmp, 0, 0, new_go)
    # Graphic.m_RaycastTarget: this purely decorative label must not take touches.
    require(tmp[60] in (0,1), 'Unexpected Graphic layout'); tmp[60] = 0
    bodies = [(parent_id, objs[parent_id], objs[parent_id].save_typetree(parent)),
              (new_go, src_go, src_go.save_typetree(go)), (new_rect, objs[rect_id], objs[rect_id].save_typetree(rect)),
              (new_canvas, bytype['CanvasRenderer'], bytype['CanvasRenderer'].save_typetree(canvas)), (new_label, template, bytes(tmp))]
    def row(i,o,offset,length): return struct.pack('<qqIi', i, offset, length, o.type_id)
    table = b''.join(row(i,o,o.byte_start-h.data_offset,o.byte_size) for i,o in objs.items())
    start = bank.find(table, 48, h.data_offset); require(start >= 52, 'Object table layout not matched')
    count = one((p for p in range(start-7, start-3) if bank[p:p+4] == u32(len(objs)) and not any(bank[p+4:start])), 'Object count not matched')
    table_end = start+len(table); parent_row = start + list(objs).index(parent_id)*24
    tail = bytearray(); rows = bytearray(); edits = []; insertion_size = 4*24
    for i, obj, body in bodies:
        tail += bytes(-(len(bank)+len(tail)-h.data_offset)%8); at = len(bank)+len(tail); tail += body
        r = row(i,obj,at-h.data_offset,len(body))
        if i == parent_id: edits.append((parent_row+8, 12, r[8:20]))
        else: rows += r
    tail += bytes(-(len(bank)+len(tail)-h.data_offset)%8)
    size = len(bank)+len(tail)+insertion_size
    edits += [(20,20,struct.pack('>IQQ',h.metadata_size+insertion_size,size,h.data_offset+insertion_size)),
              (count,4,u32(len(objs)+4)), (table_end,0,bytes(rows)), (len(bank),0,bytes(tail))]
    new = apply_edits(bank, edits); check = read(bytes(new)); newobj = check.objects[new_label]
    require(check.objects[new_go].peek_name() == 'RotoSubtitle' and check.objects[parent_id].read().m_Children[-1].m_PathID == new_rect, 'New label hierarchy did not round-trip')
    require(check.objects[bytype['MonoBehaviour'].path_id].get_raw_data() == legacy and newobj.get_raw_data() == tmp, 'Scene readback mismatch')
    slot = dict(lengthAt=newobj.byte_start+88, sizeAt=table_end+3*24+16, objectEnd=newobj.byte_start+len(tmp), prefix=PRE.decode(), suffix=POST.decode(), max=len(MARK))
    return sorted(edits), slot, len(new)
