import unittest
from measurement import FirstStop,POINTS,position

class Geometry(unittest.TestCase):
    def test_two_views_required_and_independent_of_requested_stop(self):
        self.assertIsNone(position([(10,90),(10,120)],[(10,80)]));self.assertIsNone(position([],[(10,80)]))
        self.assertEqual(position([(90,90)],[(90,90)]),[-12,14,-10])
        for k,points in POINTS.items():
            with self.subTest(k=k):
                meter=FirstStop(k);meter.observe(points[0]);meter.observe(None);self.assertEqual(meter.matched,[])
                for p in [points[2],points[2],points[1],points[1]]:meter.observe(p)
                self.assertEqual(meter.index,2);self.assertEqual(meter.matched,[points[2]]*2)
if __name__=='__main__':unittest.main()
