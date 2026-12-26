"""Read the actual signed export and verify every stored pose and slope against the original clips."""
import copy,math,re,struct,zipfile
from recipe import ASSET,BANK,CLIPS,select,read,require

def verify_clips(stock,apk,fast):
    def extract(path):
        with zipfile.ZipFile(path) as z:banks,_=select(z.read(ASSET),re.compile(re.escape(BANK)))
        s=read(banks[BANK]);return {n:o.read_typetree() for o in s.objects.values() if o.type.name=='AnimationClip' and (n:=o.peek_name()) in CLIPS}
    orig=extract(stock);got=extract(apk);require(set(got)==set(orig)==set(CLIPS),'Missing player camera clip');result=[]
    def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
    def slope(x):return {k:slope(v) for k,v in x.items()} if isinstance(x,dict) else f32(x*10)
    for name in CLIPS:
        a=orig[name];b=got[name];after=[];before=[]
        for key in ('m_PositionCurves','m_RotationCurves','m_ScaleCurves'):
            for ca,cb in zip(a[key],b[key],strict=True):
                for k,l in zip(ca['curve']['m_Curve'],cb['curve']['m_Curve'],strict=True):
                    before.append(k['time']);after.append(l['time'])
                    if fast:
                        k['time']=f32(k['time']/10);k['inSlope']=slope(k['inSlope']);k['outSlope']=slope(k['outSlope'])
        require(a==b,'Curve content or unrelated animation settings differ');result.append(dict(clip=name,keys=len(after),original=max(before),exported=max(after),sampleRate=b['m_SampleRate']))
    return result
