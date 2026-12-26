"""Inventory named render settings, stock menu templates and the boot playlist on Mobile 1.3.3.
No executable, game asset or private file is emitted. Used to choose reversible data-only settings.
"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'spawn-lab'), str(ROOT/'intro-lab')]
from selector import Bank, PRESET
from survey import Level
from recipe import ASSET, stock_zip, select, read

def show(title, row): print('::notice title='+title+'::'+json.dumps(row,separators=(',',':')),flush=True)

def main(apk):
    with stock_zip(apk) as z:
        raw=z.read(ASSET);level=Level(z,raw);chunks,_=select(raw,re.compile(r'globalgamemanagers|level0'));settings=read(chunks['globalgamemanagers']);bank=Bank(read(chunks['level0']),level)
        for o in settings.objects.values():
            if o.type.name=='QualitySettings':
                t=o.read_typetree();show('Quality tiers',{'current':t.get('m_CurrentQuality'),'platform':t.get('m_PerPlatformDefaultQuality')});
                for i,q in enumerate(t['m_QualitySettings']):show('Quality '+str(i),{k:v for k,v in q.items() if type(v) in (str,int,float,bool) and not any(w in k.lower() for w in ('streaming','terrain','async','particle'))})
            elif o.type.name=='PlayerSettings':
                t=o.read_typetree();show('Render and loading settings',{k:v for k,v in t.items() if re.search(r'dpi|frame.?tim|frame.?pac|scalingmode|splashscreenlogos',k,re.I)})
        show('Preset geometry',{p:{k:v for k,v in bank.named(PRESET+p).read_typetree().items() if k in ('m_AnchorMin','m_AnchorMax','m_AnchoredPosition','m_Pivot','m_SizeDelta','m_LocalScale')} for p in ('','/TextOption')});counts={}
        for o in bank.sf.objects.values():
            if o.type.name!='MonoBehaviour':continue
            k=level.script(o)[1]
            if k in ('UnityEngine.UI.RectMask2D','UnityEngine.UI.Mask','UnityEngine.UI.Dropdown','TMPro.TMP_Dropdown'):counts[k]=counts.get(k,0)+1
        show('Stock UI components',counts)
if __name__=='__main__':main(Path(sys.argv[1]))
