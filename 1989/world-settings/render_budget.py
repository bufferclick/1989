"""Compile one conservative Mobile 1.3.3 render profile. No FPS cap, time, AI or physics edits.
The pack selects a name. Only the built-in recipe supplies serialized settings or field positions.
"""
import copy
import re
import struct


def mobile_budget(kind, original):
    tree = copy.deepcopy(original)
    if kind == 'PlayerSettings':
        if tree['resolutionScalingMode'] != 0:
            raise ValueError('Expected native-resolution stock player')
        tree.update(resolutionScalingMode=1, targetPixelDensity=240)  # Unity Fixed DPI, not Android wm density
    elif kind == 'QualitySettings':
        for q in tree['m_QualitySettings']:
            # Never raise an existing budget. Keep the user's selected quality tier and framerate.
            q.update(resolutionScalingFixedDPIFactor=min(1.,q['resolutionScalingFixedDPIFactor']),
                     globalTextureMipmapLimit=max(1,q['globalTextureMipmapLimit']),
                     lodBias=min(.5,q['lodBias']),enableLODCrossFade=False,
                     softVegetation=False,particleRaycastBudget=min(16,q['particleRaycastBudget']))
    else:
        raise ValueError('Unexpected settings object')
    return tree


def extend(raw, groups):
    from recipe import select, read, directory, one, require, sha, expand
    name='globalgamemanagers';parts,_=select(raw,re.compile(name));data=parts[name];sf=read(data)
    _,_,blocks,banks=directory(raw);base=banks[name][0];edited=bytearray(data);by={b['sourceAt']:b for b in groups};expected={}
    for kind in ('PlayerSettings','QualitySettings'):
        obj=one((o for o in sf.objects.values() if o.type.name==kind),kind)
        old=obj.get_raw_data();tree=obj.read_typetree();require(obj.save_typetree(tree)==old,'No exact '+kind+' layout')
        wanted=mobile_budget(kind,tree);new=obj.save_typetree(wanted);expected[obj.path_id]=wanted
        require(len(old)==len(new) and old!=new,kind+' not a fixed-size edit')
        for j in range(0,len(old),4):
            a,b=old[j:j+4],new[j:j+4]
            if a==b:continue
            require(len(b)==4,'Unaligned render field');at=obj.byte_start+j;abs_at=base+at
            pos,phys,n,used,bits=one((r for r in blocks if r[0]<=abs_at and abs_at+4<=r[0]+r[2]),'Graphics settings block')
            if phys not in by:
                row=dict(pos=pos,sourceAt=phys,layout=[n,used,bits],before=sha(expand(raw[phys:phys+used],bits&63,n)),edits=[]);groups.append(row);by[phys]=row
            op=[abs_at-pos,struct.unpack('<i',a)[0],struct.unpack('<i',b)[0]]
            by[phys].setdefault('renderBudget',[]).append(op);require(edited[at:at+4]==a,'Overlapping graphics edits');edited[at:at+4]=b
    check=read(bytes(edited));require(all(check.objects[k].read_typetree()==v for k,v in expected.items()),'Graphics profile readback failed')
    require(all(check.objects[k].get_raw_data()==o.get_raw_data() for k,o in sf.objects.items() if k not in expected),'Changed an unrelated settings object')
    groups.sort(key=lambda r:r['sourceAt'])
