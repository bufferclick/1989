"""Authored deform transforms in navigation-parent space, not a sampled animation.
The fitted visual needs the *posed* joint lengths as well as the mesh bind. Keep
all scale/shear accumulated down the hierarchy, in the same RH space as mobile_rig.
No original surface, clip, or scene object is copied into the descriptor.
"""
from selector import add, rotate, require


def actor_pose(bank, renderer):
    holder = bank.named('Entities/Granny-Stuff/GrannyParent').path_id
    transforms = {}

    def point(node, p):
        seen = set()
        while node != holder:
            require(node and node not in seen and len(seen) < 80, 'Joint outside living actor')
            seen.add(node)
            if node not in transforms:
                transforms[node] = bank.sf.objects[node].read_typetree()
            tr = transforms[node]
            scale, rotation, offset = (tr[k] for k in ('m_LocalScale', 'm_LocalRotation', 'm_LocalPosition'))
            p = add(tuple(offset[k] for k in 'xyz'), rotate(tuple(rotation[k] for k in 'xyzw'),
                    tuple(scale[k] * v for k, v in zip('xyz', p))))
            node = tr['m_Father']['m_PathID']
        return (p[0], p[1], -p[2])

    result = {}
    for ptr in renderer['m_Bones']:
        node = ptr['m_PathID']; require(ptr['m_FileID'] == 0, 'External deform bone')
        name = bank.names[bank.level.trgo[node]]
        origin = point(node, (0., 0., 0.)); matrix = []
        # Convert both sides of the affine map (RH joint local -> RH nav local).
        for basis in ((1., 0., 0.), (0., 1., 0.), (0., 0., -1.)):
            axis = point(node, basis)
            matrix.extend(x-y for x, y in zip(axis, origin)); matrix.append(0.)
        require(name not in result, 'Ambiguous deform joint')
        result[name] = matrix + [*origin, 1.]
    require(len(result) == 39, 'Different living actor rig')
    return result
