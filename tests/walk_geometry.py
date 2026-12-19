"""960x540 walk/rehearsal controls. Only the final digitizer position is rounded."""

import math

BUTTONS = {
    "interact": (0.965, 0.63, 152),
    "use": (0.965, 0.34, 152),
    "crouch": (0.965, 0.98, 152),
    "skip": (0.836, 0, 108),
}
# Rasterizing a view can move a narrow visible patch by a pixel. These offsets
# only turn the camera: Interact still requires the intended real pick ray.
PATCH = [
    (a * 0.014, b * 0.014)
    for a, b in (
        (0, 0),
        (0, -1),
        (0, 1),
        (-1, 0),
        (1, 0),
        (-1, -1),
        (1, -1),
        (-1, 1),
        (1, 1),
        (0, -2),
        (0, 2),
        (-2, 0),
        (2, 0),
    )
]


def pad_pixel(cx, cy, radius, yaw, dx, dz):
    c, s = math.cos(yaw), math.sin(yaw)
    return round(cx + radius * (dx * c - dz * s)), round(
        cy - radius * (dx * s + dz * c)
    )


def look_drag(q, point, eye_height, offset, w, h, board_height):
    dx, dy, dz = point[0] - q.x, point[1] - q.y - eye_height, point[2] - q.z
    yaw = math.remainder(math.atan2(dx, dz) + offset[0] - q.yaw, math.tau)
    pitch = math.atan2(dy, math.hypot(dx, dz)) + offset[1] - q.pitch
    x, y = round(w * 0.52), round(h * 0.43)
    end = (
        x + round(max(-w * 0.38, min(w * 0.38, yaw * board_height / 2.5))),
        y - round(max(-h * 0.32, min(h * 0.32, pitch * board_height / 2.5))),
    )
    return (x, y), end
