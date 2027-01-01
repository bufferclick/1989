import unittest
from PIL import Image,ImageDraw
from option_slider import LEFT,RIGHT,Y,state

class SliderReadback(unittest.TestCase):
    def test_requires_rail_and_exactly_one_handle(self):
        im=Image.new('L',(1440,720),30);paint=ImageDraw.Draw(im)
        def knob(x):paint.ellipse((x-12,Y-12,x+12,Y+12),fill=245)
        knob(LEFT);self.assertIsNone(state(im));paint.rectangle((LEFT,Y-3,RIGHT,Y+3),fill=190)
        self.assertIs(state(im),False);knob(RIGHT);self.assertIsNone(state(im));paint.rectangle((LEFT-15,Y-15,LEFT+16,Y+15),fill=30);self.assertIs(state(im),True)
