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
    # Candidate *literal names* around the authored mobile Options groups, not any player's values.
    markers=re.compile(r'FOV|FPS|Volume|Sensitivity|^Customi[sz]ed|^Granny|^Grandpa|^Purchased|^Purchase|^Bought|^Diff|^Achiev|^Escape|^Music|^Vsync|Bloom|Occlus|Outline|Quality|Flashlight|^Slider|^Toggle|^Chase|^Version|^Preset|^Achievement|^Fog|^Extra|^Brightness|^Master|Joystick|Shadows|^Controls|^FXAA|^Effects|^Audio|^Ambient|^NMMode|^Coins$',re.I)
    print('::notice title=Option names from stock::'+json.dumps(sorted(k for k in literals if markers.search(k) and re.fullmatch('[a-zA-Z0-9_]{2,40}',k)))[:11500])
    coords={key+axis for key in ('Main','Use','Drop','Crouch','Joystick','Settings') for axis in 'XY'}
    # The signed device run showed that deleting X/Y alone leaves the stick at a
    # non-stock position. Check for per-control custom-layout selectors as well.
    flags=sorted(s for s in literals if re.fullmatch('Customi[sz]ed[A-Za-z]{1,32}',s,re.I))
    print('::notice title=Custom layout selectors::'+json.dumps(flags))
    assert set(flags)=={'Customized'+name for name in ('Main','Use','Drop','Crouch','Joystick','Settings')}
    assert coords|{'Coins'} <= literals
    print('::notice title=Local game candidates::'+json.dumps(sorted(coords|{'Coins'})))

if __name__=='__main__':survey(Path(sys.argv[1]))
