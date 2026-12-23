import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'intro-lab'),str(ROOT/'mod-studio/tools')]
from landmarks import settled_hud

class VideoTests(unittest.TestCase):
    def test_old_room_through_pause_overlay_is_not_the_restarted_hud(self):
        hud=(8,.99,.98);loading=(0,0,0);room=(8,.99,0)
        self.assertEqual(settled_hud([hud]*44+[loading]*120+[room]*9+[hud]*41),173)
        with self.assertRaises(AssertionError):settled_hud([hud]*44+[loading]*120)
