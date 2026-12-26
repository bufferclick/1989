import copy, json, sys, tempfile, unittest, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'1989/world-settings'),str(ROOT/'1989roto/tools')]
from render_budget import mobile_budget
from metrics import summarize
import compiler,projects

class Budget(unittest.TestCase):
    def test_opt_in_contract(self):
        p=ROOT/'1989roto/mods-src/granny-optimized'; _,parts=projects.source(p);key=projects.OPTIMIZED
        self.assertEqual(set(parts),{key,projects.LIBRARY_ICON})
        for bad in ({'profile':'extreme'},{'profile':'mobile','clock':4},{'profile':True},None):
            with self.assertRaises(ValueError):projects.check_slots({key:json.dumps(bad).encode()})
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'go.roto';compiler.make(p,out);self.assertEqual(out.read_bytes(),(ROOT/'1989/mods/GrannyOptimized.roto').read_bytes())
    def test_quality_only(self):
        q={'shadows':0,'lodBias':.25,'globalTextureMipmapLimit':2,'resolutionScalingFixedDPIFactor':.8,'softVegetation':True,'enableLODCrossFade':True,'particleRaycastBudget':4,'vSyncCount':1};base={'m_CurrentQuality':0,'m_QualitySettings':[q,dict(q,lodBias=1,globalTextureMipmapLimit=0,particleRaycastBudget=30)]};old=copy.deepcopy(base);low,high=mobile_budget('QualitySettings',base)['m_QualitySettings'];self.assertEqual(low,dict(q,softVegetation=False,enableLODCrossFade=False));self.assertEqual(high,dict(low,lodBias=.5,globalTextureMipmapLimit=1,particleRaycastBudget=16));self.assertEqual(base,old)
        p={'resolutionScalingMode':0,'targetPixelDensity':30,'m_SplashScreenLogos':[1]};self.assertEqual(mobile_budget('PlayerSettings',p),dict(p,resolutionScalingMode=1,targetPixelDensity=240))
    def test_weight_time_not_fps(self):
        stamps=[x*10**9 for x in range(20)]+[24*10**9];r=summarize(stamps);self.assertEqual((r['intervals'],r['fps'],r['medianMs'],r['longestMs']),(20,.83,1000,5000));
        for bad in ([1,2,3],stamps+[stamps[-1]],stamps[::-1]):
            with self.assertRaises(ValueError):summarize(bad)
if __name__=='__main__':unittest.main()
