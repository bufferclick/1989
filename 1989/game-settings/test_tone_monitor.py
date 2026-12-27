"""Classifier calibration, not a substitute for sound from the running game."""
import math, struct, unittest
from tone_monitor import RATE, TONES, classify, sample


class MonitorTest(unittest.TestCase):
    @staticmethod
    def reading(fn):return classify(b''.join(struct.pack('<h',int(fn(i/RATE))) for i in range(RATE)))['longest']

    def test_rejects_silence_and_a_single_matching_note(self):
        for fn in (lambda t:0, lambda t:3030*math.sin(2*math.pi*330*t)):
            self.assertEqual(self.reading(fn),dict.fromkeys(TONES,0))

    def test_finds_only_selected_pair_after_mixer_downmix(self):
        for key,hz in TONES.items():
            stats=self.reading(lambda t:(sample(hz,0,t)+sample(hz,1,t))*.3+240*math.cos(2*math.pi*120*t))
            self.assertEqual(stats,dict.fromkeys(TONES,0)|{key:10})
