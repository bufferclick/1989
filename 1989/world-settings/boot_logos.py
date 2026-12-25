"""Remove two named credits and reduce only the remaining authored display duration by 50×.
Keep the first entry, Unity's splash flags, all sprites, and every unrelated serialized object.
Only small integers/copy ranges are emitted; never ship PlayerSettings or a logo image.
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
    seq=encoded(logos);require(old.count(seq)==1,'Ambiguous boot playlist');at=old.index(seq);next_tree=copy.deepcopy(tree);remaining=copy.deepcopy(logos[:1]);require(remaining[0]['duration']==2.,'Unexpected first logo duration');remaining[0]['duration']=struct.unpack('<f',struct.pack('<f',2./50))[0];next_tree['m_SplashScreenLogos']=remaining;fresh=o.save_typetree(next_tree);delta=len(old)-len(fresh);require(delta==32 and fresh==old[:at]+encoded(remaining)+old[at+len(seq):],'Boot edit would affect another field')
    info=struct.pack('<qqIi',o.path_id,o.byte_start-sf.header.data_offset,o.byte_size,o.type_id);meta=body[:sf.header.data_offset];require(sf.header.version==22 and meta.count(info)==1,'Missing object size');size_at=meta.index(info)+16
    end=o.byte_start+len(old);pos=o.byte_start+at
    ops=[('int',size_at,len(old),len(fresh)),('int',pos,3,1),('int',pos+16,struct.unpack('<I',struct.pack('<f',2.))[0],struct.unpack('<I',struct.pack('<f',remaining[0]['duration']))[0]),('copy',pos+len(seq),pos+20,end-pos-len(seq)),('zero',end-delta,delta,0)]
    def apply(buf,ops):
        for kind,a,b,c in ops:
            if kind=='int':require(struct.unpack_from('<I',buf,a)==(b,),'Different source int');struct.pack_into('<I',buf,a,c)
            elif kind=='copy':buf[b:b+c]=buf[a:a+c]
            else:buf[a:a+b]=bytes(b)
    edited=bytearray(body);apply(edited,ops);check=read(bytes(edited));require(check.objects[o.path_id].read_typetree()==next_tree,'Changed a boot field outside playlist');require(all(check.objects[k].get_raw_data()==v.get_raw_data() for k,v in sf.objects.items() if k!=o.path_id),'Changed unrelated game settings')
    _,_,blocks,banks=directory(raw);start=banks[bank][0];by={b['sourceAt']:b for b in groups}
    for kind,a,b,c in ops:
        lo=min(a,b) if kind=='copy' else a;hi=max(a,b)+c if kind=='copy' else a+(4 if kind=='int' else b)
        p,phys,n,used,bits=one((r for r in blocks if r[0]<=start+lo and start+hi<=r[0]+r[2]),'Credit file crosses a block');offset=start-p
        if phys not in by:
            row=dict(pos=p,sourceAt=phys,layout=[n,used,bits],before=sha(expand(raw[phys:phys+used],bits&63,n)),edits=[]);groups.append(row);by[phys]=row
        row=by[phys];require(all(not lo+offset<=e['at']<hi+offset for e in row['edits']),'World override overlaps boot settings');row.setdefault('boot',[]).append([kind,a+offset,b+offset if kind=='copy' else b,c])
    groups.sort(key=lambda b:b['sourceAt'])
    return names[1:]
