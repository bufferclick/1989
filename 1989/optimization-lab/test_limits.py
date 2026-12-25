import json,unittest
from PIL import Image,ImageDraw
from limit_label import FIX,read_limit

class Limits(unittest.TestCase):
    def test_all_real_captions_and_mismatched_handle(self):
        spec=json.loads((FIX/'captions.json').read_bytes())
        for row in spec['stops']:
            with Image.open(FIX/row['mask']) as mask:
                frame=Image.new('L',(1440,720));frame.paste(mask.convert('L'),spec['box'][:2]);draw=ImageDraw.Draw(frame);x=row['tapX'];draw.rectangle((x-5,376,x+5,391),255)
            self.assertEqual(read_limit(frame),(row['caption'],1.0));draw.rectangle((900,376,1140,391),0)
            with self.assertRaises(ValueError):read_limit(frame)
    def test_144_handle_stops_inside_rail(self):
        spec=json.loads((FIX/'captions.json').read_bytes());im=Image.new('L',(1440,720))
        with Image.open(FIX/'5-144.png') as mask:im.paste(mask.convert('L'),spec['box'][:2])
        draw=ImageDraw.Draw(im);draw.rectangle((1110,376,1123,391),255)
        self.assertEqual(read_limit(im)[0],'FPS Limit (144)')
        draw.rectangle((1110,376,1123,391),0);draw.rectangle((1080,376,1092,391),255)
        with self.assertRaises(ValueError):read_limit(im)
    def test_independent_stock_default(self):
        with Image.open(FIX.parent/'play-menu/after-visuals.png') as frame:self.assertEqual(read_limit(frame)[0],'FPS Limit (60)')
    def test_masked_out_value(self):
        spec=json.loads((FIX/'captions.json').read_bytes());frame=Image.new('L',(1440,720))
        with Image.open(FIX/'5-144.png') as mask:frame.paste(mask.convert('L'),spec['box'][:2])
        draw=ImageDraw.Draw(frame);draw.rectangle((1121,376,1131,391),255);draw.rectangle((1059,317,1162,365),0)
        with self.assertRaises(ValueError):read_limit(frame)
if __name__=='__main__':unittest.main()
