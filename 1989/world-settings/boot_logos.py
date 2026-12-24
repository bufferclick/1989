"""Turn off the standard Unity PlayerSettings splash for the exact stock input.
Remove the optional playlist; do not touch the engine, license checks, sprite images,
Android's system launch surface, unrelated game settings or Day 1 gameplay.
"""
import copy,re,struct
from recipe import select,read,directory,expand,sha,one,require


def extend(raw, groups):
    bank='globalgamemanagers';parts,_=select(raw,re.compile(r'globalgamemanagers(?:\.assets)?'))
    body=parts[bank];sf=read(body);sprites=read(parts[bank+'.assets']);o=one((o for o in sf.objects.values() if o.type.name=='PlayerSettings'),'Boot settings')
    old=o.get_raw_data();tree=o.read_typetree();require(o.save_typetree(tree)==old and tree['m_ShowUnitySplashScreen'] and tree['m_ShowUnitySplashLogo'],'Unsupported boot format')
    logos=tree['m_SplashScreenLogos'];require([x['logo'] for x in logos]==[{'m_FileID':1,'m_PathID':p} for p in (1726,1727,1728)] and sf.externals[0].path==bank+'.assets','Different startup playlist')
    names=[sprites.objects[v['logo']['m_PathID']].peek_name() for v in logos];require(names==['','DVloperskylt3','OmGiCredit_GrannyProjects'],'Unexpected credit sprites')
    def encoded(rows):return struct.pack('<I',len(rows))+b''.join(struct.pack('<iqf',v['logo']['m_FileID'],v['logo']['m_PathID'],v['duration']) for v in rows)
    seq=encoded(logos);require(old.count(seq)==1,'Ambiguous boot playlist');at=old.index(seq)
    # Locate the named boolean fields by serializing each change independently.
    # They precede the variable-length array; accept no other change, even padding.
    flags=[];base=bytearray(old);next_tree=copy.deepcopy(tree)
    for field in ('m_ShowUnitySplashScreen','m_ShowUnitySplashLogo'):
        probe=copy.deepcopy(tree);probe[field]=False;updated=o.save_typetree(probe)
        require(len(updated)==len(old),'Unexpected splash setting size')
        offset=one((i for i,(a,b) in enumerate(zip(old,updated)) if a!=b),'Splash setting is not one byte')
        require(offset<at and old[offset]==1 and updated[offset]==0 and offset not in flags,'Unexpected splash boolean')
        flags.append(offset);base[offset]=0;next_tree[field]=False
    next_tree['m_SplashScreenLogos']=[];fresh=o.save_typetree(next_tree);delta=len(old)-len(fresh)
    require(delta==len(seq)-4 and fresh==base[:at]+encoded([])+base[at+len(seq):],'Unexpected change outside named boot fields')
    info=struct.pack('<qqIi',o.path_id,o.byte_start-sf.header.data_offset,o.byte_size,o.type_id);meta=body[:sf.header.data_offset];require(sf.header.version==22 and meta.count(info)==1,'Missing object size');size_at=meta.index(info)+16
    end=o.byte_start+len(old);pos=o.byte_start+at
    ops=[('byte',o.byte_start+offset,1,0) for offset in flags]
    ops.extend([('int',size_at,len(old),len(fresh)),('int',pos,3,0),('copy',pos+len(seq),pos+4,end-pos-len(seq)),('zero',end-delta,delta,0)])
    def apply(buf,ops):
        for kind,a,b,c in ops:
            if kind=='int':require(struct.unpack_from('<I',buf,a)==(b,),'Different source int');struct.pack_into('<I',buf,a,c)
            elif kind=='byte':require(buf[a]==b,'Different source byte');buf[a]=c
            elif kind=='copy':buf[b:b+c]=buf[a:a+c]
            else:buf[a:a+b]=bytes(b)
    edited=bytearray(body);apply(edited,ops);check=read(bytes(edited));require(check.objects[o.path_id].read_typetree()==next_tree,'Changed an unrelated boot field');require(all(check.objects[k].get_raw_data()==v.get_raw_data() for k,v in sf.objects.items() if k!=o.path_id),'Changed unrelated game settings')
    _,_,blocks,banks=directory(raw);start=banks[bank][0];by={b['sourceAt']:b for b in groups}
    for kind,a,b,c in ops:
        lo=min(a,b) if kind=='copy' else a;hi=max(a,b)+c if kind=='copy' else a+(4 if kind=='int' else 1 if kind=='byte' else b)
        p,phys,n,used,bits=one((r for r in blocks if r[0]<=start+lo and start+hi<=r[0]+r[2]),'Credit file crosses a block');offset=start-p
        if phys not in by:
            row=dict(pos=p,sourceAt=phys,layout=[n,used,bits],before=sha(expand(raw[phys:phys+used],bits&63,n)),edits=[]);groups.append(row);by[phys]=row
        row=by[phys];require(all(not lo+offset<=e['at']<hi+offset for e in row['edits']),'World override overlaps boot settings');row.setdefault('boot',[]).append([kind,a+offset,b+offset if kind=='copy' else b,c])
    groups.sort(key=lambda b:b['sourceAt'])
    return names[1:]
