"""Survey *names*, not live save values, on the pinned offline title. Is there a
plain game-authored layout or reward interface? A matching name alone is not proof.
"""
import json,re,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stock-lab'))
from public_assets import stock_zip


def survey(apk):
    with stock_zip(apk) as z:
        entry,=[p for p in z.namelist() if p.endswith('/global-metadata.dat')]
        b=z.read(entry)
    assert struct.unpack_from('<II',b)==(0xfab11baf,31)
    table,n,chars,size,names,ns=struct.unpack_from('<6I',b,8)
    assert n%8==0 and 0<table<table+n<=chars<chars+size<=len(b) and 0<names<names+ns<=len(b)
    simple=re.compile(rb'[a-zA-Z0-9_. -]{1,64}')
    literals=set()
    for length,offset in struct.iter_unpack('<II',b[table:table+n]):
        s=b[chars+offset:chars+offset+length]
        if simple.fullmatch(s):literals.add(s.decode())
    groups={
        'layout literals':(literals,r'button|btn|control|pos[xy]|[xy]pos|position|joystick|drop[xy]|crouch[xy]|interact[xy]|[xyz]$'),
        'wallet literals':(literals,r'coin|gold|currency|wallet|balance'),
        'game API names':({s.decode() for s in b[names:names+ns].split(b'\0') if simple.fullmatch(s)},r'coin|gold|wallet|currency|savebutton|buttonpos'),
    }
    for group,(values,pat) in groups.items():
        hits=sorted(v for v in values if re.search(pat,v,re.I))
        # Separate bounded annotations; read them through the normal checks API.
        for i in range(0,len(hits),65):print(f'::notice title={group} {i}::'+json.dumps(hits[i:i+65]))

if __name__=='__main__':survey(Path(sys.argv[1]))
