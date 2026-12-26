"""A stale SurfaceFlinger layer must not masquerade as the current game frame count."""
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from title_observation import active_surface, observe


class SurfaceSample(unittest.TestCase):
    def test_live_layer_identity(self):
        pkg='app.test';base='SurfaceView[app.test/Game](BLAST)#';old=base+'12';live=base+'34'
        stats=f'layerName = {old}\ntotalFrames = 319\n\nlayerName = {live}\ntotalFrames = 17\n'
        self.assertEqual(active_surface(stats,pkg,{live}),(live,17))
        for package,names in [(pkg,{old,live}),(pkg,set()),('other',{live})]:
            self.assertEqual(active_surface(stats,package,names),(None,None))

    def test_missing_process_keeps_foreground(self):
        def shell(*args):
            if args[0]=='pidof':raise subprocess.CalledProcessError(1,args)
            if args[:2]==('dumpsys','window'):return 'mCurrentFocus=launcher/Home'
            return ''
        r=SimpleNamespace(shell=shell,base=SimpleNamespace(snap=lambda pkg:None,foreground=lambda:'launcher'))
        with patch('title_observation.time.sleep'):
            x=observe(r,'game','stock-control',False)
        self.assertEqual((x['pid'],x['foreground'],x['windowFocus'],x['visibleTitle']),('','launcher',False,False))
        self.assertEqual(x['surfaceFrames'],[None,None]);self.assertIsNone(x['lastCaptureSha256'])

if __name__=='__main__':unittest.main()
