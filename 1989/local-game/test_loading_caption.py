"""Recording classifier regressions. Real OCR and first Play are exercised on device."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np
from loading_caption import caption


class CaptionTest(unittest.TestCase):
    def frame(self, bar=None):
        g=np.zeros((90,360),np.uint8)
        for x in range(110,250,10):g[38:50,x:x+4]=204
        if bar is not None:g[58:61,103:257]=bar
        return g

    def measure(self, frames, words=b'wait a sec :3'):
        with TemporaryDirectory() as tmp, patch('loading_caption.get_ffmpeg_exe',return_value='ffmpeg'), \
             patch('loading_caption.subprocess.check_output',return_value=np.stack(frames).tobytes()), \
             patch('loading_caption.subprocess.run',return_value=SimpleNamespace(stdout=words)):
            shot=Path(tmp)/'loading.png';result=caption('boot.mp4',shot)
            self.assertTrue(shot.read_bytes().startswith(b'\x89PNG'));return result

    def test_plain_caption_and_no_progress_rail(self):
        self.assertEqual(self.measure([self.frame(),self.frame()]),('wait a sec :3',2))
        for luminance in (71,255):
            # Same cached glyphs must not let a later empty or filled rail pass.
            with self.subTest(luminance=luminance),self.assertRaisesRegex(AssertionError,'progress rail'):
                self.measure([self.frame(),self.frame(luminance)])

    def test_empty_frame_or_wrong_words_are_not_the_caption(self):
        with self.assertRaises(AssertionError):self.measure([np.zeros((90,360),np.uint8)])
        with self.assertRaises(AssertionError):self.measure([self.frame()],b'other text')
