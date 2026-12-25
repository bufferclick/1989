"""A stale SurfaceFlinger layer must not masquerade as the current game frame count."""
import unittest
from title_observation import active_surface


class SurfaceSample(unittest.TestCase):
    def test_live_layer_identity(self):
        pkg='app.test';base='SurfaceView[app.test/Game](BLAST)#';old=base+'12';live=base+'34'
        stats=f'layerName = {old}\ntotalFrames = 319\n\nlayerName = {live}\ntotalFrames = 17\n'
        self.assertEqual(active_surface(stats,pkg,{live}),(live,17))
        for package,names in [(pkg,{old,live}),(pkg,set()),('other',{live})]:
            self.assertEqual(active_surface(stats,package,names),(None,None))

if __name__=='__main__':unittest.main()
