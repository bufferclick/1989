import unittest
import numpy as np
from audition_output import RATE, match, original_window


class OutputTest(unittest.TestCase):
    def test_distinguishes_restarted_original_from_unrelated_loud_music(self):
        rng=np.random.default_rng(133);ref=rng.normal(0,1600,RATE//2);ref-=ref.mean()
        raw=rng.normal(0,230,5*RATE);to_pcm=lambda x:x.astype('<i2').tobytes()
        self.assertLess(match(to_pcm(raw),ref)['peak'],.35)
        at=2*RATE;raw[at:at+len(ref)]+=.6*ref;score=match(to_pcm(raw),ref)
        self.assertEqual(score['atMs'],2000);self.assertLess(score['beforeTap'],.35);self.assertGreater(score['peak'],.65)
        raw[:len(ref)]+=ref;self.assertGreater(match(to_pcm(raw),ref)['beforeTap'],.65)

    def test_locates_onset_from_source_not_from_a_quiet_window(self):
        # The loud passage starts 500 ms into the stock clip. A contaminant
        # present in its first tenth must be kept for the classifier to see.
        pcm=np.zeros(5*RATE,dtype='<i2');pcm[2*RATE:2*RATE+RATE//10]=123
        at,part=original_window(pcm.tobytes(),2500,RATE//2)
        self.assertEqual(at,2000);self.assertEqual(len(part),4*RATE)
        self.assertEqual(np.frombuffer(part,'<i2')[:RATE//10].min(),123)
        for peak in (1640,4200):
            with self.assertRaises(ValueError):original_window(pcm.tobytes(),peak,RATE//2)

    def test_cold_original_requires_all_samples_after_a_delayed_onset(self):
        start=26400;peak_ms=3800;offset=RATE//2
        self.assertEqual(round(peak_ms*RATE/1000)-offset,start)
        with self.assertRaises(ValueError):original_window(bytes(37524*2),peak_ms,offset)
        complete=(start+2*RATE)*2
        self.assertEqual(original_window(bytes(complete),peak_ms,offset),(3300,bytes(4*RATE)))
        with self.assertRaises(ValueError):original_window(bytes(complete-2),peak_ms,offset)
