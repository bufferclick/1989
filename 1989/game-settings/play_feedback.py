"""Place the original UI/SoundClick playback before the Play page starts changing.
Keep the authored clip, volume, source, page transitions and GameManager.OnClickPlay.
"""

def unique(calls,name,target):
    hits=[c for c in calls if c['m_MethodName']==name]
    if len(hits)!=1 or hits[0]['m_Target']!={'m_FileID':0,'m_PathID':target}:
        raise ValueError('Missing or ambiguous title '+name)
    return hits[0]


def title_cue(calls,direct):
    unique(calls,'OnClickSound',4240);v=unique(calls,'set_volume',2102)
    if (v['m_Mode'],v['m_Arguments']['m_FloatArgument'])!=(4,1.) or direct['m_MethodName']!='Play' or direct['m_Target']!=v['m_Target'] or direct['m_Mode']!=1:
        raise ValueError('Unknown stock title feedback')
    return [v,direct]


def prioritize(calls,direct):
    unique(calls,'OnClickPlay',4240)
    return title_cue(calls,direct)+[c for c in calls if c['m_MethodName'] not in ('OnClickSound','set_volume')]
