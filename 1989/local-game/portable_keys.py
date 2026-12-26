"""Compile a closed set of offline option/progress names from the *pinned* game's
literal table. No file from a user or a .roto can add to this list. Values are only
read in the signed game's own context, on an explicit export of a SAF document.
"""
import argparse,json,re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'stock-lab'))
from public_assets import stock_zip

# UI control names in the offline reference. Only exact matching literal names in Mobile
# 1.3.3 can be used; for example, don't assume the PC-only FOVDegrees exists on mobile.
OPTIONS='''FOV FOVDegrees FPSValue ModelQualityScale sensitivity volume sound Quality Outlines Occlusion OcclusionCullingOP Vsync Music Diff difficulty Granny Grandpa GrannyWP Spider Extras SP NM Dark Trap ExTraps ExtraLocks Smooth Lights Slendrina Limping FlashLight Glitches Flash MotionBlur DepthOfField Chase ChaseEffect AmbientOcclusion Bloom ImageEff Version VersionControl Preset PresetChoosin Holiday CustomChase LavaMode Coins'''.split()
TEXT='Seed CustomSeed Language'.split()

def stock_names(apk):
    with stock_zip(apk) as z:
        member,=[p for p in z.namelist() if p.endswith('/global-metadata.dat')];b=z.read(member)
    assert struct.unpack_from('<II',b)==(0xfab11baf,31)
    table,n,chars,size=struct.unpack_from('<4I',b,8);assert n%8==0 and table+n<=chars and chars+size<=len(b)
    names=set()
    for k,o in struct.iter_unpack('<II',b[table:table+n]):
        v=b[chars+o:chars+o+k]
        if re.fullmatch(rb'[A-Za-z][A-Za-z0-9_]{0,55}',v):names.add(v.decode('ascii'))
    return names

def registry(names,extra):
    option={k.lower() for k in OPTIONS+extra};text={k.lower() for k in TEXT}
    controls={s for k in ('Main','Drop','Use','Settings','Joystick','Crouch') for s in ('Customized'+k,k+'X',k+'Y')}
    flags=re.compile(r'(?:[A-Z][A-Z0-9_]{0,27}_BOUGHT|(?:EASY|NOR|NORMAL|HARD|EX|IM|HOL|ACH)_[A-Za-z0-9_]{1,42})')
    scalars=sorted(k for k in names if k.lower() in option or k in controls or flags.fullmatch(k));strings=sorted(k for k in names if k.lower() in text)
    assert controls|{'sensitivity','FOV','Coins','GRANDPA_BOUGHT'}<=set(scalars) and len(scalars)<512 and not set(scalars)&set(strings);return scalars,strings

def compile_keys(apk,target):
    extra=json.loads((Path(__file__).with_name('offline-options.json')).read_text());assert isinstance(extra,list) and all(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,55}',s) for s in extra)
    scalars,text=registry(stock_names(apk),extra)
    target.write_text('package app.buffer.n1989.game;\nfinal class StockSettingsNames {\n static final String NUMBER="'+' '.join(scalars)+'";\n static final String TEXT="'+' '.join(text)+'";\n}\n');print('Reviewed portable names:',len(scalars),'numeric;',len(text),'text.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('apk',type=Path);p.add_argument('java',type=Path);a=p.parse_args();compile_keys(a.apk,a.java)
