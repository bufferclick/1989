"""Initial presentation of the signed 1.3.3 title. The Android loading page already
covers entry to this scene. Keep MainMenu's live Image for subsequent transitions.
"""


def clear_entry_curtain(image, component, binding):
    # Fail closed on a different layout. In particular, don't turn an input
    # blocker transparent, disable an object, or alter the colour of title art.
    if (binding != {'m_FileID':0, 'm_PathID':component} or
            image['m_Sprite'] != {'m_FileID':0, 'm_PathID':0} or
            not image['m_Enabled'] or image['m_RaycastTarget'] or
            image['m_Color'] != dict(r=0., g=0., b=0., a=1.)):
        raise ValueError('Expected the stock MainMenu.BlackFade decorative curtain')
    image['m_Color']['a'] = 0.
