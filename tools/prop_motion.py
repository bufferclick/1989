"""Convert the selected Unity local animation tracks into world-relative poses.

The renderer and collision queries share these samples. Translation uses the
whole parent transform (including scale); quaternion rotations use its axes.
"""

import math

import numpy as np


def track(clip, path, parent, axes, rest):
    curves = clip["tracks"]
    pos = curves["p"].get(path, [])
    rot = curves["q"].get(path, [])
    times = sorted({k[0] for k in pos + rot})
    if not times or times[-1] <= 0:
        raise ValueError(f"No moving track for {clip['name']}/{path}")

    def sample(keys, t, quaternion=False):
        i = int(np.searchsorted([k[0] for k in keys], t, side="right"))
        if i == 0 or i == len(keys):
            return np.array(keys[max(0, i - 1)][1:])
        a, b = np.array(keys[i - 1][1:]), np.array(keys[i][1:])
        k = (t - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0])
        if quaternion and np.dot(a, b) < 0:
            b = -b
        y = a + (b - a) * k
        return y / np.linalg.norm(y) if quaternion else y

    frames = []
    for t in times:
        d = (
            parent[:3, :3] @ (sample(pos, t) - np.asarray(rest["p"]))
            if pos
            else np.zeros(3)
        )
        if rot:
            q = sample(rot, t, True)
            q0 = np.asarray(rest["q"])
            w = q[3] * q0[3] + q[:3] @ q0[:3]
            v = axes @ (q0[3] * q[:3] - q[3] * q0[:3] - np.cross(q[:3], q0[:3]))
            rel = np.array([*v, w])
            rel /= np.linalg.norm(rel)
        else:
            rel = np.array([0.0, 0.0, 0.0, 1.0])
        assert math.isfinite(t) and np.isfinite(rel).all()
        frames.append([t, d.round(6).tolist(), rel.round(7).tolist()])
    return {"seconds": times[-1], "frames": frames}
