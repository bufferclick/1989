"""Calibrate the frame reader; none of these synthetic motions is a gameplay result."""
import unittest
from pathlib import Path
from PIL import Image
from held_gesture import agreement, crouched, posture_mask, room_scale, horizontal_look

HUD = Path(__file__).resolve().parents[1]/'checks/results/mobile-1.3.3/catalog-pages/after-tips-50.png'


class HeldFrameTest(unittest.TestCase):
    def test_missing_icon_and_displaced_standing_are_not_crouches(self):
        with Image.open(HUD) as im: standing=posture_mask(im)
        blank=Image.new('1',standing.size); displaced=blank.copy(); displaced.paste(standing,(0,40))
        self.assertEqual(agreement(blank,blank),0)
        for wrong in (blank,standing,displaced): self.assertFalse(crouched(wrong,standing))
        # Compress the same figure with the feet still planted, then restore it.
        x,y,u,v=standing.getbbox();short=standing.crop((x,y,u,v)).resize((u-x,(v-y)//2),Image.Resampling.NEAREST)
        sample=blank.copy();sample.paste(short,(x,v-short.height))
        self.assertTrue(crouched(sample,standing));self.assertEqual(agreement(standing,standing),1)

    def test_grey_ring_is_not_the_white_thumb_or_a_patch_of_wall(self):
        from ring_readback import ring_fraction
        from PIL import ImageDraw
        # Stock and moved frames from the original, observed mobile HUD. The
        # ring and the thumb are separate graphics in both locations.
        root=HUD.parents[1]/'hud-profiles'
        for name,center,old in [('01-original.png',(210,522),(414,462)),('02-profile-a.png',(414,462),(210,522)),('03-profile-b.png',(553,549),(414,462))]:
            with Image.open(root/name) as im:
                self.assertGreater(ring_fraction(im,center),.8);self.assertLess(ring_fraction(im,old),.32)
        blank=Image.new('RGB',(1440,720),(123,123,123));ImageDraw.Draw(blank).ellipse((132,444,288,600),fill='white')
        self.assertEqual(ring_fraction(blank,(210,522)),0.)

    def test_camera_pan_is_not_forward_motion(self):
        import cv2, numpy as np
        # Many independently located details inside the fixed room crop.
        rng=np.random.default_rng(19);room=np.zeros((720,1440),np.uint8)
        for x,y in zip(rng.integers(290,1210,390),rng.integers(110,563,390)):
            cv2.rectangle(room,(int(x),int(y)),(int(x+7),int(y+6)),175,-1)
        origin=Image.fromarray(room)
        def moved(scale,dx):
            affine=cv2.getRotationMatrix2D((720,360),0,scale);affine[0,2]+=dx
            return room_scale(origin,Image.fromarray(cv2.warpAffine(room,affine,(1440,720))))
        for scale,dx in ((1.,0),(1.,6),(1.02,0)):
            factor,inliers=moved(scale,dx);self.assertAlmostEqual(factor,scale,delta=.0015);self.assertGreaterEqual(inliers,20)

    def test_look_needs_multiple_horizontal_world_displacements(self):
        from unittest.mock import patch
        import numpy as np
        def traces(values):return [(np.array([[1.,0.,dx],[0.,1.,dy]]),35) for dx,dy in values]
        for steps in ([(0,0)]*6,[(9,0)]+[(0,0)]*5,[(2,7)]*6,[(2,0),(-2,0)]*3):
            with patch('held_gesture.room_transform',side_effect=traces(steps)),self.assertRaises(ValueError):horizontal_look(range(7))
        for dx in (-4,4):
            with patch('held_gesture.room_transform',side_effect=traces([(dx,.1)]*6)):
                r=horizontal_look(range(7));self.assertEqual((r['pixels'],r['segments'],r['minInliers']),(8,2,35))
        with patch('held_gesture.room_transform',side_effect=ValueError('untrackable')),self.assertRaises(ValueError):horizontal_look(range(7))


if __name__=='__main__':unittest.main()
