"""Locate first-party parameters inside the composed UnityFS output, not stock offsets."""
from recipe import one

def starts(rows,blocks):
    sizes={b['sourceAt']:b['size'] for b in blocks};offset=0;out={}
    for _,at,n,c,f in rows:out[at]=offset;offset+=sizes.get(at,n)
    return out

def bank_start(banks,name,growth):
    a=banks[name][0];return a+sum(g for k,g in growth.items() if sum(banks[k])<=a)

def param(blocks,positions,p,n):
    b=one((row for row in blocks if positions[row['sourceAt']]<=p and p+n<=positions[row['sourceAt']]+row['size']),'Parameter crossed an edited block');return b,p-positions[b['sourceAt']]
