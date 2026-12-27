"""Place the original UI/SoundClick playback before the Play page starts changing.
Keep the authored clip, volume, source, page transitions and GameManager.OnClickPlay.
"""

def prioritize(calls,direct):
    def unique(name,target):
        indexes=[i for i,c in enumerate(calls) if c['m_MethodName']==name]
        if len(indexes)!=1:raise ValueError('Expected one stock Play '+name)
        i=indexes[0]
        if calls[i]['m_Target']!={'m_FileID':0,'m_PathID':target}:raise ValueError('Wrong Play '+name+' target')
        return i
    callback=unique('OnClickSound',4240);volume=unique('set_volume',2102);unique('OnClickPlay',4240)
    v=calls[volume]
    if (v['m_Mode'],v['m_Arguments']['m_FloatArgument'])!=(4,1.) or direct['m_MethodName']!='Play' or direct['m_Target']!=v['m_Target'] or direct['m_Mode']!=1:
        raise ValueError('Unknown stock title feedback')
    return [v,direct]+[c for i,c in enumerate(calls) if i not in (callback,volume)]
