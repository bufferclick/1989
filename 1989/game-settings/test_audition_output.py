import unittest
import numpy as np
from audition_output import RATE, match


class OutputTest(unittest.TestCase):
    def test_distinguishes_restarted_original_from_unrelated_loud_music(self):
        rng=np.random.default_rng(133);ref=rng.normal(0,1600,RATE//2);ref-=ref.mean()
        raw=rng.normal(0,230,5*RATE);to_pcm=lambda x:x.astype('<i2').tobytes()
        self.assertLess(match(to_pcm(raw),ref)['peak'],.35)
        at=2*RATE;raw[at:at+len(ref)]+=.6*ref;score=match(to_pcm(raw),ref)
        self.assertEqual(score['atMs'],2000);self.assertLess(score['beforeTap'],.35);self.assertGreater(score['peak'],.65)
        raw[:len(ref)]+=ref;self.assertGreater(match(to_pcm(raw),ref)['beforeTap'],.65)
