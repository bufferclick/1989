import unittest
from PIL import Image, ImageDraw
from opponent import GRANNY, MUSIC, STOCK, checked, granny_on


class OpponentTest(unittest.TestCase):
    def test_independent_music_and_granny(self):
        with Image.open(STOCK) as ref: frame=ref.convert('RGB')
        self.assertTrue(checked(frame, MUSIC))
        frame.paste(frame.crop((459,142,494,177)),(200,142))
        self.assertFalse(checked(frame, MUSIC))
        self.assertTrue(checked(frame, GRANNY))

    def test_stock_controls_at_both_scales(self):
        with Image.open(STOCK) as ref:
            frame = ref.convert('RGB')
        for checked in (True, False):
            if not checked:
                frame.paste(frame.crop((458, 142, 494, 177)), (313, 142))
            for scale in (1, 0.8):
                surface = frame.resize((int(1440*scale), int(720*scale)), Image.Resampling.BILINEAR)
                self.assertIs(granny_on(surface.resize(frame.size, Image.Resampling.BILINEAR)), checked)
        ImageDraw.Draw(frame).rectangle((312, 140, 350, 178), fill='gray')
        with self.assertRaises(ValueError):
            granny_on(frame)


if __name__ == '__main__':
    unittest.main()
