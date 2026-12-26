"""Position-feedback steering for the disposable Android playthrough. A box may
settle a few centimetres differently at another frame rate. When a contact
stalls, try walkable neighbouring cells instead of requiring that exact box
arrangement. The only observations are the player's presented feet and yaw.
"""

import heapq
import math


def follow(path, read, push):
    """push(world_dx, world_dz) makes one real held-pad update; read() = state."""

    def attempt(x, z, tolerance):
        best = math.inf
        stalled = 0
        for _ in range(2600):
            q = read()
            dx, dz = x - q.x, z - q.z
            length = math.hypot(dx, dz)
            if length < tolerance:
                return True
            if length + 0.014 < best:
                best, stalled = length, 0
            else:
                stalled += 1
            if stalled > 16:
                return False
            # Each near-target analogue update is rounded by the digitizer.
            # If that lands on the same pixel repeatedly, use a firmer nudge
            # rather than asking a stationary thumb to move by half a pixel.
            span = 0.38 if stalled >= 5 and length < 0.12 else 0.65
            push(dx / max(length, span), dz / max(length, span))
        return False

    def bypass(index):
        q = read()
        x0, z0 = q.x, q.z
        # Aim for the route *beyond* the obstruction, not the precise point
        # formerly occupied by a loose chair/cardboard box. Stay on this floor.
        k = index
        while (
            k + 1 < len(path)
            and math.hypot(path[k][0] - x0, path[k][2] - z0) < 1.55
            and abs(path[k + 1][1] - q.y) < 1.1
            and math.hypot(path[k + 1][0] - x0, path[k + 1][2] - z0) < 3.2
        ):
            k += 1
        wx, wy, wz = path[k]
        width = 0.4
        key = lambda x, z: (round((x - x0) / width), round((z - z0) / width))
        goal = key(wx, wz)
        if (
            max(map(abs, goal)) > 9
        ):  # long straight section: rejoin it just past the obstacle
            d = math.hypot(wx - x0, wz - z0)
            wx = x0 + 2.2 * (wx - x0) / d
            wz = z0 + 2.2 * (wz - z0) / d
            goal = key(wx, wz)
            k -= 1
        if goal == (0, 0):
            return k if k < len(path) - 1 else None
        closed = set()
        for _ in range(96):
            q = read()
            start = key(q.x, q.z)
            if abs(q.y - wy) > 1.3:
                return None
            if math.hypot(q.x - wx, q.z - wz) < 0.10:
                return k
            seen = {start: (0, None)}
            heap = [(math.dist(start, goal), start)]
            while heap:
                _, cell = heapq.heappop(heap)
                if cell == goal:
                    break
                for a, b in (
                    (-1, 0),
                    (1, 0),
                    (0, -1),
                    (0, 1),
                    (-1, -1),
                    (-1, 1),
                    (1, -1),
                    (1, 1),
                ):
                    dest = cell[0] + a, cell[1] + b
                    if (cell, dest) in closed or max(map(abs, dest)) > 10:
                        continue
                    cost = seen[cell][0] + math.hypot(a, b)
                    if dest not in seen or cost + 1e-5 < seen[dest][0]:
                        seen[dest] = (cost, cell)
                        heapq.heappush(heap, (cost + math.dist(dest, goal), dest))
            if goal not in seen:
                return None
            end = goal
            while seen[end][1] not in (None, start):
                end = seen[end][1]
            x, z = (
                (wx, wz) if end == goal else (x0 + width * end[0], z0 + width * end[1])
            )
            if not attempt(x, z, 0.06):
                if end == start:
                    # Contact cuts through the last cell: approach its other side.
                    if (
                        k < len(path) - 1
                        and math.hypot(x - read().x, z - read().z) < 0.28
                    ):
                        return k
                    return None
                closed.add((start, end))
                closed.add((end, start))
        return None

    def landing(i):
        # Once a real fall has begun, do not steer back onto the recorded
        # upper lip. Rejoin the same nearby descent/landing, not another room.
        q = read()
        y = path[i][1]
        if q.y > y - 0.55:
            return i
        for j in range(i + 1, min(i + 12, len(path))):
            xx, yy, zz = path[j]
            if yy < y - 0.6 and yy < q.y + 0.4 and math.hypot(xx - q.x, zz - q.z) < 1.1:
                return j
        return i

    i = 0
    while i < len(path):
        i = landing(i)
        x, y, z = path[i]
        edge = any(
            abs(path[j][1] - y) > 0.10 for j in (i - 1, i + 1) if 0 <= j < len(path)
        )
        if not attempt(x, z, 0.014 if edge or i + 1 == len(path) else 0.075):
            next_i = landing(i)
            if next_i != i:
                i = next_i
                continue
            # At a flat resting place two pad pixels (~0.025 world units)
            # can straddle the desired point. This is only an arrival test:
            # the next tap still needs a visible target inside normal reach.
            # Do not skip a lip, a fall, a different floor or a real obstacle.
            q = read()
            if not edge and abs(q.y - y) < 0.08 and math.hypot(q.x - x, q.z - z) < 0.03:
                i += 1
                continue
            new = bypass(i)
            if new is None and (next_i := landing(i)) != i:
                i = next_i
                continue
            assert new is not None, ("blocked route", i, path[i], read())
            i = new
        elif read().y > y + 0.65 and (
            i + 1 == len(path) or path[i + 1][1] < read().y - 0.5
        ):
            for _ in range(16):
                was = read().y
                push(0.0, 0.0)
                if read().y <= y + 0.35 or abs(read().y - was) < 0.005:
                    break
        i += 1
