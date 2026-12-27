"""Read the six fitted parts from the installed visual, not from the source GLB.
UV tiles independently identify each part. A file accepted with a missing hat,
dropped prop, blanket head weight or a stock-material fallback is not a pass.
"""
import math
import struct

INPUT = 'eb55994258405808b362f47678079ee673c6f9606a5c36c210455ee2ee22a801'
NAMES = ('body', 'eyes', 'hat', 'key', 'rope', 'prop')
ATTACHED = ('Bip01 Head', 'Bip01 Head', 'Bip01 Neck', 'Bip01 Neck', 'Bip01 R Hand')


def fitted_parts(vertices, indices, drawn, bones):
    triangles = struct.unpack_from(f'<{drawn}H', indices)
    assert len(triangles) % 3 == 0 and drawn > 12000
    sets = [set() for _ in NAMES]
    counts = [0] * len(NAMES)
    for i in range(0, drawn, 3):
        cells = set()
        for vertex in triangles[i:i+3]:
            assert vertex < 4096
            u,v = struct.unpack_from('<2f', vertices, 4096*24+16*vertex)
            col,row = math.floor(1024*u/341),math.floor(1024*(1-v)/341)
            assert 0 <= col < 3 and 0 <= row < 2
            cells.add(3*row+col)
        cell, = cells  # No triangle spans materials, including reduced faces.
        sets[cell].update(triangles[i:i+3]); counts[cell] += 1
    result = {}
    for part, (ids, name) in enumerate(zip(sets, NAMES)):
        assert len(ids) >= 20, 'Missing visual part: '+name
        influenced = set()
        for i in ids:
            weights = struct.unpack_from('<4f4i', vertices, 4096*40+32*i)
            assert min(weights[:4]) >= 0 and abs(sum(weights[:4])-1) < .001
            for w,k in zip(weights[:4], weights[4:]):
                if w:
                    assert 0 <= k < len(bones)
                    influenced.add(bones[k])
        if part == 0:
            assert len(influenced) >= 15 and {'Bip01 Head','Bip01 L Foot','Bip01 R Foot'} <= influenced
        else:
            assert influenced == {ATTACHED[part-1]}, (name,influenced)
        result[name] = dict(vertices=len(ids),triangles=counts[part],attachment=ATTACHED[part-1] if part else 'skinned')
    assert sum(r['vertices'] for r in result.values()) == len(set(triangles)) > 1700
    return result
