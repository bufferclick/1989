"""Calibration with original synthetic signals only; no device-audio claims here."""
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from click_monitor import click_channels, match, passed
from tone_monitor import CUE_RATE as RATE, TONES, classify, output_pcm


def pcm(x):
    return np.asarray(x, dtype='<i2').tobytes()


class ClickMonitorTest(unittest.TestCase):
    def test_shape_not_just_a_loud_sound_or_a_tap(self):
        rng = np.random.default_rng(109)
        duration = RATE // 5
        cue = rng.normal(0, 1100, duration) * np.exp(-np.arange(duration) / (.08 * RATE))
        t = np.arange(RATE * 3) * 2 * np.pi / RATE
        ambient = 1000 * np.sin(t * 220) + rng.normal(0, 35, RATE * 3)
        for f in (680, 744, 883, 947):  # loud title fixture over a quieter transient
            ambient += 1800 * np.sin(t * f)
        ref = pcm(cue)
        no_tap = match(pcm(ambient), ref)
        no_tap['fixtureTitleWindows'] = classify(pcm(ambient), dict.fromkeys(TONES, 1.), RATE)['longest']['title']

        def take(clip, start):
            x = ambient.copy()
            x[start:start + duration] += .6 * clip
            return match(pcm(x), ref)

        when = RATE * 3 // 2
        press = take(cue, when)
        scores = {'noTap': no_tap, 'Play': press, 'Mod Menu': press, 'Close': press}
        self.assertTrue(passed(scores))
        self.assertEqual(press['atMs'], 1500)
        self.assertFalse(passed(scores | {'Close': take(cue[::-1], when)}))
        self.assertFalse(passed(scores | {'Play': take(cue, RATE)}))  # before input
        self.assertFalse(passed(scores | {'noTap': press}))
        self.assertFalse(passed(scores | {'noTap': no_tap | {'fixtureTitleWindows': 0}}))
        self.assertFalse(passed({'unavailable': 'not measured'}))

    def test_one_stereo_take_has_a_fixed_feedback_channel(self):
        left=np.array([32000, -32000, -40]);right=np.array([10000, -10000, 70]);mix,selected=click_channels(pcm(np.stack((left,right),axis=1)))
        np.testing.assert_array_equal(np.frombuffer(mix,dtype='<i2'),[21000,-21000,15]);self.assertEqual(selected,pcm(right))

    def test_recognizes_full_band_transient_after_mixer_resample_and_codec(self):
        from imageio_ffmpeg import get_ffmpeg_exe

        def chirp(t):
            return 6800 * np.sin(2 * np.pi * (4500 * t + 12500 * t**2)) * np.sin(np.pi * t / .2)**2

        # No useful signal below 4 kHz. Put the event between sample boundaries
        # on the mixer's clock and encode it through the real WebM output reader.
        mixer = 48000
        x = np.zeros(3 * mixer)
        x[72000:81600] = chirp((np.arange(9600) - .4) / mixer)
        cue = pcm(chirp(np.arange(RATE // 5) / RATE))
        with tempfile.TemporaryDirectory() as tmp:
            webm = Path(tmp) / 'synthetic.webm'
            subprocess.run([get_ffmpeg_exe(), '-loglevel', 'error', '-f', 's16le', '-ac', '1', '-ar',
                            str(mixer), '-i', 'pipe:0', '-c:a', 'libvorbis', str(webm)],
                           input=pcm(x), check=True, timeout=10)
            readback = match(output_pcm(webm, RATE), cue)
        self.assertGreaterEqual(readback['peak'], .65)
        self.assertLess(readback['beforeTap'], .35)
        self.assertAlmostEqual(readback['atMs'], 1500, delta=20)
