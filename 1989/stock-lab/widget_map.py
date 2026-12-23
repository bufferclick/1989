"""Summarize standard Unity UI descriptors, not game behaviours or event listeners."""
import collections
import math
import re
import struct
from text_labels import SENSITIVE, clean


def parse_slider(raw, owned_rects):
    """uGUI Slider fields after m_FillRect: m_HandleRect, direction, min, max,
    integer-only, initial value. The handle and any fill must actually be descendant
    RectTransforms of *this slider*. Never follow, parse or report the callbacks.
    """
    hits=[]
    for off in range(12, min(640, len(raw) - 31), 4):
        handle_file, handle_id=struct.unpack_from('<iq',raw,off)
        if handle_file or handle_id not in owned_rects or 'handle' not in owned_rects[handle_id].lower():
            continue
        fill_file, fill_id=struct.unpack_from('<iq',raw,off-12)
        if fill_file or (fill_id and fill_id not in owned_rects):continue
        direction,low,high,whole,value=struct.unpack_from('<iffIf',raw,off+12)
        if (direction not in range(4) or whole not in (0,1) or
            not all(math.isfinite(v) for v in (low,high,value)) or
            not -1000<=low<=value<=high<=1000 or high-low<.01):continue
        if whole and not all(float(v).is_integer() for v in (low,high,value)):continue
        hits.append({'minimum':low,'maximum':high,'wholeNumbers':bool(whole),'initialValue':value})
    return hits[0] if len(hits)==1 else None


def prefix_bytes(obj, size):
    r=obj.reader;saved=r.Position
    try:
        obj.reset();return r.read_bytes(min(size,obj.byte_size))
    finally:r.Position=saved


def descriptor_name(obj):
    # NamedObject.m_Name only. Do not read sprite meshes or texture pixels.
    raw=prefix_bytes(obj,140)
    if len(raw)<4:return None
    n=int.from_bytes(raw[:4],'little')
    if not 0<n<=120 or 4+n>len(raw):return None
    try:value=raw[4:4+n].decode('utf8')
    except UnicodeError:return None
    if SENSITIVE.search(value) or not re.fullmatch(r'[\w .,():+\[\]-]{1,120}',value):return None
    return value


def widget_details(sf, files, rows, identities, parents, transforms, names, bounds, active, offset):
    """Use node IDs for all joins (duplicate names in menu hierarchies are common)."""
    def lineage(go):
        path=[];seen=set()
        while go is not None and go not in seen and len(path)<40:
            path.append(go);seen.add(go);go=parents.get(go)
        return tuple(reversed(path))
    ids=[lineage(go) for go,_ in identities];subtree=collections.Counter(node for path in ids for node in path)
    controls=collections.defaultdict(set)
    for (go,_),(_,kind,*_) in zip(identities,rows):controls[go].add(kind)
    ranges=[];drawables={};home=set();witnesses=collections.defaultdict(set)
    for i,((go,obj),(path,kind,value,*_)) in enumerate(zip(identities,rows)):
        if kind=='Slider' and sf.header.endian=='<':
            targets={tid:names[child] for tid,(child,_) in transforms.items() if child in bounds and go in lineage(child)[:-1]}
            span=parse_slider(prefix_bytes(obj,690),targets)
            if span:ranges.append({'uiGroup':path[-4:],'range':span})
        if kind in ('Image','RawImage') and offset is not None and sf.header.endian=='<':
            # Both derive from MaskableGraphic, like TMP_Text. Only accept this field
            # if it resolves to the *expected* stock Sprite/Texture2D descriptor.
            b=prefix_bytes(obj,offset+12)
            if len(b)==offset+12:
                file_id,pid=struct.unpack_from('<iq',b,offset)
                target=sf if file_id==0 else (files.get(sf.externals[file_id-1].path.rsplit('/',1)[-1]) if 0<file_id<=len(sf.externals) else None)
                desc=target.objects.get(pid) if target is not None and pid else None
                if desc and desc.type.name==('Sprite' if kind=='Image' else 'Texture2D'):
                    name=descriptor_name(desc)
                    if name:drawables[i]=name
        v=clean(value).casefold() if value else ''
        if v in ('shop','achievements','v1.3.3','legacy','granny: legacy'):
            for node in ids[i][-6:]:
                if subtree[node]<=60:witnesses[node].add(v)
    for node,v in witnesses.items():
        if len(v)>=2 and (v&{'shop','achievements'}):home.add(node)
    picked=[];markers=re.compile(r'(?:granny|legacy).{0,16}(?:title|logo|name|text)|(?:logo|title).{0,16}(?:granny|legacy)|(?:^|[ _-])(?:logo|maintitle|subtitle)(?:$|[ _-])',re.I)
    for i,((go,_),(path,kind,value,*_)) in enumerate(zip(identities,rows)):
        if kind not in ('Image','RawImage','Text','TextMeshProUGUI','InputField','TMP_InputField'):continue
        asset=drawables.get(i);v=clean(value).casefold() if value else ''
        live_home=any(node in home for node in ids[i]);literal=v in ('legacy','v1.3.3','granny: legacy','granny legacy')
        marker=any(markers.search(s) for s in [*path[-2:],asset or ''])
        if not (live_home or literal or marker) or go not in bounds or any(SENSITIVE.search(s) for s in path):continue
        rect=bounds[go]
        row={'group':path[-5:],'kind':kind,'selection':'home neighbours' if live_home else 'title text' if literal else 'title-like name',
             'allAncestorsInitiallyActive':all(active.get(node,False) for node in ids[i]),'sameNodeComponents':sorted(controls[go]),'rect':rect}
        if asset:row['assetDescriptorName']=asset
        if value and kind in ('Text','TextMeshProUGUI'):row['label']=value[:160]
        picked.append(row)
    return {'sliders':ranges,'homeWitnesses':sorted({s for node in home for s in witnesses[node]}),
            'titleCandidateCount':len(picked),'titleCandidates':picked[:55], 'resolvedDrawables':len(drawables)}
