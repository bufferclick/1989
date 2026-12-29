import unittest
import numpy as np
from browser_readback import visible_action


class PaintedCaptionTest(unittest.TestCase):
    def test_divider_and_underline_are_not_a_painted_button(self):
        page=np.full((90,240,3),245,dtype=np.uint8);box=(10,10,230,80)
        page[10:12]=20;page[50:52,80:160]=25
        self.assertFalse(visible_action(page,box))
        for x in range(86,154,7):page[35:51,x:x+2]=35
        self.assertTrue(visible_action(page,box))
