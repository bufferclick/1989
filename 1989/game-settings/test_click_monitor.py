import unittest
import numpy as np
from click_monitor import match, passed
from tone_monitor import RATE


class ClickMonitorTest(unittest.TestCase):
    def test_shape_not_just_a_loud_sound_or_a_tap(self):
        rng=np.random.default_rng(109)
        duration=RATE//5;cue=rng.normal(0,1100,duration)*np.exp(-np.arange(duration)/650)
        t=np.arange(RATE*3)*2*np.pi/RATE
        ambient=1000*np.sin(t*220)+rng.normal(0,35,RATE*3)
        # Full-volume known title fixture over a much quieter transient.
        for f in (680,744,883,947):ambient+=1800*np.sin(t*f)
        pcm=lambda x:x.astype('<i2').tobytes()
        ref=pcm(cue);no_tap=match(pcm(ambient),ref)|{'fixtureTitleWindows':25}
        start=RATE*3//2
        def take(clip,at):
            x=ambient.copy();x[at:at+duration]+=.6*clip;return match(pcm(x),ref)
        press=take(cue,start)
        scores=dict(noTap=no_tap,Play=press,Close=press);scores['Mod Menu']=press
        self.assertTrue(passed(scores));self.assertEqual(press['atMs'],1500)
        self.assertFalse(passed(scores|{'Close':take(cue[::-1],start)}))
        self.assertFalse(passed(scores|{'Play':take(cue,RATE//5)}))
        self.assertFalse(passed(scores|{'noTap':press}))
        self.assertFalse(passed(scores|{'noTap':no_tap|{'fixtureTitleWindows':0}}))
        self.assertFalse(passed({'unavailable':'not measured'}))
