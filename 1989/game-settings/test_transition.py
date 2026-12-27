import unittest
import numpy as np
from menu_transition import samples


class Transition(unittest.TestCase):
    def test_black_white_and_paused_controls(self):
        frames=np.full((12,18,28),110,np.uint8);frames[:,:,:8]=25
        trace=[n*100_000_000 for n in range(18)];before,after=trace[7],trace[8]
        self.assertEqual(samples(frames,trace,before,after)['maxTapGapMs'],100)
        for flat in (0,255):
            bad=frames.copy();bad[6]=flat
            with self.assertRaises(AssertionError):samples(bad,trace,before,after)
        with self.assertRaises(AssertionError):samples(frames,trace[:4]+trace[13:],before,after)
