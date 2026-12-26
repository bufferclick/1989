import unittest
from types import SimpleNamespace

from walk_pad import follow


class SteeringTests(unittest.TestCase):
    def test_quantized_arrival_on_flat_garage_floor(self):
        # Actual signed-run observation: the pickable door is in front of
        # the intended endpoint; the last 0.016-unit oscillation is not a wall.
        at = SimpleNamespace(x=2.710, y=1.637, z=-4.068)
        follow([[2.72, 1.637, -4.08]], lambda: at, lambda *_: None)

    def test_near_in_xz_is_not_arrival_on_a_different_floor(self):
        at = SimpleNamespace(x=2.710, y=7.628, z=-4.068)
        with self.assertRaisesRegex(AssertionError, "blocked route"):
            follow([[2.72, 1.637, -4.08]], lambda: at, lambda *_: None)
