"""Reserve only metadata words on the existing music clips; preserve stock audio sources,
chase scripts, mixer routing, cutscenes and original samples. New PCM banks are appended
once per track to the same external resource when a player chooses a WAV.
"""
import copy,re,struct
from recipe import directory,select,read,require,one,expand,sha

CLIPS={0:{'title':('MainMenu','Menu_Christmas','Halloween_MenuMusic')},1:{'background':('BackgroundMusic','Christmas_IngameMusic'), 'chase':('ChaseMusic','ChaseMusic_Old','ChaseMusic_Granny2','ChaseMusic_Granny3','NightmareChase','Granny2_NightmareChase','Granny3_NightmareChase','ChaseLava','ChristmasHuntMusic','HalloweenHuntMusic'),'spider':('MomSpiderChase',)}}

def extend(raw,groups):
    _,_,blocks,banks=directory(raw);data,_=select(raw,re.compile(r'sharedassets[01]\.assets'));by={r['sourceAt']:r for r in groups}
    for i,tracks in CLIPS.items():
        name=f'sharedassets{i}.assets';s=read(data[name]);clips=[o for o in s.objects.values() if o.type.name=='AudioClip'];base=banks[name][0]
        for category,targets in tracks.items():
            for label in targets:
                o=one((o for o in clips if o.peek_name()==label),label);old=o.get_raw_data();t=o.read_typetree();require(o.save_typetree(t)==old and t['m_Resource']['m_Source']==f'sharedassets{i}.resource','Unknown streamed clip')
                for k in ('m_Offset','m_Size','m_Length','m_Frequency','m_Channels','m_CompressionFormat','m_BitsPerSample','m_LoadType'):
                    test=copy.deepcopy(t);d=test['m_Resource'] if k in ('m_Size','m_Offset') else test;v=d[k];d[k]=123.625 if k=='m_Length' else 21313537
                    new=o.save_typetree(test);j=one((j for j in range(0,len(old),4) if new[j:j+4]!=old[j:j+4]),'Expected one low word '+label+'/'+k);require(len(new)==len(old) and old[:j]==new[:j] and old[j+4:]==new[j+4:],'Clip layout shifted')
                    at=base+o.byte_start+j;pos,phys,n,c,f=one((r for r in blocks if r[0]<=at and at+4<=r[0]+r[2]),'Clip crosses block');row=by.get(phys)
                    if row is None:
                        row=dict(pos=pos,sourceAt=phys,layout=[n,c,f],before=sha(expand(raw[phys:phys+c],f&63,n)),edits=[]);by[phys]=row;groups.append(row)
                    row.setdefault('music',[]).append([at-pos,category,k,struct.unpack_from('<i',old,j)[0]])
    groups.sort(key=lambda r:r['sourceAt'])
