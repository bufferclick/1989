import unittest
from PIL import Image,ImageDraw
from review_caption import match, REF

class Review(unittest.TestCase):
    def test_own_room_only(self):
        for n in range(1,5):
            with Image.open(REF/f'room-{n}.png') as image:
                self.assertEqual(match(image,n),1)
                for wrong in set(range(1,5))-{n}:
                    with self.assertRaises(ValueError):match(image,wrong)
                full=Image.new('1',(image.width,image.height+7));full.paste(image,(0,7));self.assertEqual(match(full,n),1)
                ImageDraw.Draw(full).text((20,19),'oom)',fill=1)
                with self.assertRaises(ValueError):match(full,n)
if __name__=='__main__':unittest.main()
