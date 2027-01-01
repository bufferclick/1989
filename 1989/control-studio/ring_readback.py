"""Read the grey ring independently of the bright thumb in the API-34 trial.
The stock face is 105 canvas units at 2.627×, on a 1080-unit-high Canvas.
Check a neutral, continuous band with *two edges*. Flat grey, white disks and
incidental room detail are not ring measurements. No searching near the tap.
"""
import numpy as np

_ANGLE = np.arange(120) * (2 * np.pi / 120)
_RAYS = np.stack((np.cos(_ANGLE), np.sin(_ANGLE)), axis=1)


def ring_fraction(frame, center, scale=1.):
    if frame.size != (1440,720):raise ValueError('Unexpected gameplay viewport')
    diameter = 105 * 2.62746763 * frame.height / 1080 * scale
    rgb = np.asarray(frame.convert('RGB'), dtype=np.int16)

    def spokes(radius):
        x,y = np.rint(center + _RAYS * (diameter * radius)).astype(int).T
        if x.min()<0 or y.min()<0 or x.max()>=frame.width or y.max()>=frame.height:
            raise ValueError('Ring falls outside the frame')
        return rgb[y,x]

    band = np.stack([spokes(k) for k in (.473,.479,.485,.491)])
    mid = np.median(band,axis=0); light = mid.mean(axis=1)
    grey = (np.ptp(mid,axis=1)<23) & (light>72) & (light<178)
    even = np.max(np.abs(band-mid),axis=(0,2))<=16
    inside = np.max(np.abs(spokes(.440)-mid),axis=1)>=10
    outside = np.max(np.abs(spokes(.533)-mid),axis=1)>=10
    return round(float(np.mean(grey & even & inside & outside)),3)


def observe(frames, points, zone):
    origin=points['still'];target=points[zone+'Down']
    # While moving, the deflected white thumb may hide one arc. The rest of
    # the ring must stay at the original DOWN, not follow its thumb.
    return dict(rest=ring_fraction(frames['still'],origin), mounted=ring_fraction(frames[zone+'Down'],target),
                held=ring_fraction(frames[zone+'Held'],target), beforeCancel=ring_fraction(frames['beforeCancel'],target),
                restored=min(ring_fraction(frames[name],origin) for name in ('leftUp','rightUp','normalUp','cancelled')),
                duplicate=max(ring_fraction(frames[name],origin) for name in (zone+'Down',zone+'Held','beforeCancel')),
                leftBehind=max(ring_fraction(frames[name],target) for name in (zone+'Up','cancelled')))
