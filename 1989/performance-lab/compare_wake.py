"""Build the *old* stacked 200× bed-camera case for the paired timing trial.
Both games still use the same 20× scene clock, lighter bed camera and handoff.
Never packaged in the Android player. Only fixed, already reviewed wake slots.
"""
import base64,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'intro-lab'))
from bundle import trial_bundle
from recipe import directory,expand,sha,require
from trial import make


def compounded(z,raw,spec):
    clips={r['sourceAt']:r for r in spec['blocks']}
    out=bytearray(base64.b64decode(spec['onlyWakeHeader']))
    for pos,at,n,used,flags in directory(raw)[2]:
        data=raw[at:at+used];r=clips.pop(at,None)
        if r:
            require(r['layout']==[n,used,flags] and r['pos']==pos,'Different wake block')
            data=bytearray(expand(data,flags&63,n));require(sha(data)==r['before'],'Different source keys')
            for op in ('time','slope'):
                for (index,) in struct.iter_unpack('<H',base64.b64decode(r[op],validate=True)):
                    offset=4*index;v,=struct.unpack_from('<f',data,offset)
                    struct.pack_into('<f',data,offset,v/10 if op=='time' else v*10)
            require(sha(data)==r['after'],'Not the previous Classic Wake timings')
        out+=data
    require(not clips,'Missing wake blocks')
    return trial_bundle(z,bytes(out),spec)


if __name__=='__main__':make(Path(sys.argv[1]),Path(sys.argv[2]),compounded)
