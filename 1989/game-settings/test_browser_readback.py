import io
import unittest
from pathlib import Path
from PIL import Image
import numpy as np
from browser_readback import visible_action, scene_match


class PaintedCaptionTest(unittest.TestCase):
    def test_divider_and_underline_are_not_a_painted_button(self):
        page=np.full((90,240,3),245,dtype=np.uint8);box=(10,10,230,80)
        page[10:12]=20;page[50:52,80:160]=25
        self.assertFalse(visible_action(page,box))
        for x in range(86,154,7):page[35:51,x:x+2]=35
        self.assertTrue(visible_action(page,box))

    def test_detail_is_required_inside_the_sheet_not_just_at_its_edges(self):
        def image(raw):
            out=io.BytesIO();Image.fromarray(raw).save(out,'PNG');return out.getvalue()
        rng=np.random.default_rng(128);room=rng.integers(25,200,size=(80,160),dtype=np.uint8)
        sheet=room//2+20;sheet[16:21,28:125]=220
        self.assertGreaterEqual(scene_match(image(sheet),image(room)),4)
        # Same outside the sheet with bright rows of text on a featureless fill.
        sheet[8:78,12:155]=48;sheet[16:21,28:125]=220
        with self.assertRaises(AssertionError):scene_match(image(sheet),image(room))

    def test_lettering_does_not_hide_all_of_the_room_in_observed_adjacent_frames(self):
        ref=Path(__file__).resolve().parents[1]/'checks/results/working-player/post-26.23'
        self.assertGreaterEqual(scene_match((ref/'library.jpg').read_bytes(),(ref/'uncovered.jpg').read_bytes(),title=True),4)

    def test_shared_title_foreground_is_not_room_scenery(self):
        rng=np.random.default_rng(175);a=np.full((80,160),40,dtype=np.uint8)
        for x,y,r,b in ((98,8,135,30),(25,36,50,65)):
            a[y:b,x:r]=rng.integers(20,250,size=(b-y,r-x),dtype=np.uint8)
        buf=io.BytesIO();Image.fromarray(a).save(buf,'PNG');raw=buf.getvalue()
        with self.assertRaises(AssertionError):scene_match(raw,raw,title=True)

    def test_many_overlapping_matches_on_one_room_feature_do_not_count(self):
        rng=np.random.default_rng(131);room=rng.integers(30,210,size=(80,160),dtype=np.uint8);sheet=room.copy();sheet[8:78,12:155]=40
        sheet[27:37,46:60]=room[27:37,46:60]
        def png(a):
            f=io.BytesIO();Image.fromarray(a).save(f,'PNG');return f.getvalue()
        with self.assertRaises(AssertionError):scene_match(png(sheet),png(room))

    def test_observed_pre_fix_library_has_two_blank_targets(self):
        old=Path(__file__).resolve().parents[1]/'checks/results/working-player/post-26.21/before-button-label-fix.jpg'
        with Image.open(old) as image:page=np.asarray(image.convert('RGB'))
        self.assertTrue(visible_action(page,(396,209,565,245)))   # Application status
        self.assertFalse(visible_action(page,(260,209,393,245)))  # Settings
        self.assertFalse(visible_action(page,(28,248,565,285)))   # Close
