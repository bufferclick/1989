"""The first observed, settled stock marker, determined without the request.
Units and axis calibrations are from the two 180 px / 70 unit cameras.
"""
import math

POINTS={'Granny':((.530,7.314,.670),(-18.879,13.345,-7.755),(-10.249,20.164,.595),(2.915,12.484,-23.315)),
        'Grandpa':((7.26,1.83,-3.42),(-11.98,20.16,-5.96),(9.26,12.48,-24.72),(-7.28,12.54,-38.28))}
PANELS={'Granny':(.17,.30),'Grandpa':(.43,.56)}


def position(top,front):
    candidates=[(x,z,y) for x,z in top for xx,y in front if abs(xx-x)<2.4]
    if len(candidates)!=1:return None
    x,z,y=candidates[0];return [-12+(x-90)*70/180,14+(90-y)*70/180,-10+(90-z)*70/180]


class FirstStop:
    def __init__(self,actor):self.points=POINTS[actor];self.index=None;self.seen=[];self.matched=[]
    def observe(self,p):
        if len(self.matched)>=2:return
        if p is not None and len(self.seen)<12:self.seen.append(p)
        near=[i for i,q in enumerate(self.points) if p is not None and math.dist(p,q)<2.8]
        if len(near)!=1:self.matched.clear();self.index=None;return
        if self.index!=near[0]:self.matched.clear();self.index=near[0]
        self.matched.append(p)
