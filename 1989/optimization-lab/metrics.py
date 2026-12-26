"""Summarise one uninterrupted window of actual game buffer timestamps, including stalls."""
from math import ceil
from statistics import median


def summarize(stamps):
    dt=[(b-a)/1e6 for a,b in zip(stamps,stamps[1:])]
    if len(dt)<8 or min(dt)<=0 or sum(dt)<10000:
        raise ValueError('Missing or discontinuous frame window')
    return dict(intervals=len(dt),seconds=round(sum(dt)/1000,3),fps=round(1000*len(dt)/sum(dt),2),
                medianMs=round(median(dt),2),p95Ms=round(sorted(dt)[ceil(.95*len(dt))-1],2),
                longestMs=round(max(dt),2),over33ms=sum(x>100/3 for x in dt))
