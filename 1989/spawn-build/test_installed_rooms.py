import hashlib
import sys
import unittest
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/'wake-lab'), str(root/'world-settings')]
from installed_rooms import logical_digest
from signed_defaults import quiet_player


class SignedBaselineTest(unittest.TestCase):
    def test_content_and_addresses_across_block_boundaries(self):
        # Keep the leading byte, gap, trailing byte and a whole untouched bank.
        import lz4.block
        contents = b'!old-title/touch-me-not|room?'
        compressed = lz4.block.compress(contents[:8], store_size=False)
        tail = contents[8:]
        rows = [(0,0,8,len(compressed),2),(8,len(compressed),len(tail),len(tail),0)]
        banks = {'title':(1,9), 'other':(11,12), 'scene':(24,4)}
        got, digest = logical_digest(compressed+tail, rows, banks, {'title':b'menu','scene':b'new-selector'})
        self.assertEqual({'title':(1,4),'other':(6,12),'scene':(19,12)}, got)
        self.assertEqual(hashlib.sha256(b'!menu/touch-me-not|new-selector?').hexdigest(),digest)
        self.assertEqual((banks,hashlib.sha256(contents).hexdigest()),logical_digest(compressed+tail,rows,banks,{}))

    def test_only_the_quiet_playlist_changes(self):
        logos = [{'logo':{'m_FileID':1,'m_PathID':n}, 'duration':2.} for n in (1726,1727,1728)]
        original = dict(m_ShowUnitySplashScreen=True,m_ShowUnitySplashLogo=True,m_SplashScreenLogos=logos,targetPixelDensity=410)
        signed = quiet_player(original)
        self.assertEqual(len(logos),3)
        self.assertEqual(signed['m_SplashScreenLogos'],[dict(logos[0],duration=0.03999999910593033)])
        self.assertEqual(signed | {'m_SplashScreenLogos':logos},original)
        with self.assertRaises(AssertionError):quiet_player(original | {'m_SplashScreenLogos':logos[::-1]})


if __name__ == '__main__':unittest.main()
