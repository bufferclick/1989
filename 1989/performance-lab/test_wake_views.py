import unittest
from PIL import Image,ImageChops
from wake_views import measure,SIZE

class WakeViewsTest(unittest.TestCase):
    def test_old_room_uniform_fade_and_held_buffers_are_not_motion(self):
        room=Image.frombytes('L',SIZE,bytes(20+((x//3*177+y//5*63)%220) for y in range(SIZE[1]) for x in range(SIZE[0])))
        blank=Image.new('L',SIZE);dim=room.point(lambda x:10+x//2);moved=ImageChops.offset(room,4,3)
        obs=measure([moved,room,blank,blank,dim,room,room,moved,moved]);self.assertEqual(obs['darkTransition'],2);self.assertEqual(obs['distinctViews'],2)
        self.assertEqual((obs['firstRoom'],obs['lastChange']),(4,7))
        self.assertEqual(measure([room,dim,moved])['distinctViews'],0)
        self.assertEqual(measure([blank,blank,room,moved,blank,blank,room])['distinctViews'],1)
