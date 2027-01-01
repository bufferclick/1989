"""Test time selection on synthetic video. Not an actor/animation observation."""
import subprocess,tempfile,unittest
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe
from encounter_clip import excerpt
from ordinary_view import costume_score


class WindowTest(unittest.TestCase):
    def test_excerpt_keeps_lead_up_and_uses_original_timeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'source.mp4';dst=Path(tmp)/'excerpt.mp4'
            subprocess.run([get_ffmpeg_exe(),'-nostdin','-loglevel','error','-f','lavfi','-i','color=black:s=720x360:r=8:d=12','-vf',"drawbox=x=240:y=60:w=200:h=200:c=magenta:t=fill:enable='between(t,8,9)'",'-c:v','libx264',str(src)],check=True,timeout=15)
            result=excerpt(src,dst,lambda im:costume_score(im,'dio'))
            self.assertTrue(7.5<=result['peakSeconds']<=9);self.assertGreater(result['colourPixels'],100)
            self.assertLessEqual(result['fromSeconds'],result['peakSeconds']-5);self.assertEqual(result['windowSeconds'],8)
            self.assertEqual(result['assessment'],'human review required')
