"""Read the binary Grandpa slider in the stock mobile Options > Unlockables.
The knob extends above and below the rail. Do not infer ON from wallet data,
the selected spawn, neighbouring checkboxes, or the slider's caption.
"""
import numpy as np

LEFT,RIGHT,Y=88,282,501


def state(frame):
    assert frame.size==(1440,720)
    g=np.asarray(frame.convert('L'));rail=g[Y-1:Y+2,LEFT+21:RIGHT-21]
    if (rail>160).mean()<.94:return None
    ends=[]
    for x in (LEFT,RIGHT):
        # Look for a knob chord in each of two bands where a bare rail is dark.
        ends.append(all(np.count_nonzero(g[row,x-9:x+10]>220)>=7 for row in (Y-7,Y+7)))
    return ends[1] if sum(ends)==1 else None
