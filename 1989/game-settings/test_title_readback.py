"""Test the detector on *independent* frames, not evidence of an installed button."""
from pathlib import Path
import unittest
from PIL import Image, ImageDraw, ImageOps
from title_readback import INK, title_ink


class TitleReadbackTest(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1]/'checks/results/mobile-1.3.3/play-menu/before-play.png'
        with Image.open(path) as im: self.frame = im.convert('L')

    def test_stock_gap_has_no_ink(self):
        with self.assertRaisesRegex(ValueError,'not matched'): title_ink(self.frame)

    def test_button_shaped_rectangle_is_not_the_words(self):
        ImageDraw.Draw(self.frame).rectangle((243,463,437,522),fill=255)
        with self.assertRaisesRegex(ValueError,'not matched'): title_ink(self.frame)

    def test_right_size_wrong_lettering(self):
        with Image.open(INK) as im: ink = ImageOps.mirror(im).resize((215,75))
        self.frame.paste(255,(233,455,448,530),ink)
        with self.assertRaisesRegex(ValueError,'not matched'): title_ink(self.frame)

    def test_expected_lettering(self):
        with Image.open(INK) as im: ink = im.resize((215,75))
        self.frame.paste(255,(233,455,448,530),ink)
        self.assertGreater(title_ink(self.frame),.7)


if __name__=='__main__': unittest.main()
