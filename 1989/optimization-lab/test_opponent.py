import unittest
from PIL import Image, ImageDraw
from opponent import granny_on, STOCK


class OpponentTest(unittest.TestCase):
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
