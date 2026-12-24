"""Test-build-only coverage tool. Add a names-only audit to one disposable preview.
Only records short identifiers from the pinned stock literal table that actually occur
in the fresh local game store. Never echo values/unknown user-defined keys, inspect
another app's files, package an audit with a release, or upload game data.
"""
import json,os,re,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stock-lab'))
from public_assets import stock_zip

def instrument(apk,source):
    assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and os.environ.get('SETTINGS_COVERAGE')=='disposable-preview'
    s=source.read_text();anchor='Map<String,Object> settings=new TreeMap<>();';assert s.count(anchor)==1
    # Do not compile the full stock literal table into a game; observe only a closed numeric
    # key grammar in the disposable run, and intersect it with stock identifiers before publishing.
    s=s.replace(anchor,anchor+'''StringBuilder audit=new StringBuilder();for(Map.Entry<String,?> row:player.getAll().entrySet())if(row.getValue() instanceof Number || row.getValue() instanceof Boolean){String k=row.getKey();if(!KEYS.contains(k)&&k.matches("[a-zA-Z][a-zA-Z0-9_]{0,47}"))audit.append(k).append(' ');}android.util.Log.i("RotoTestOptions",audit.toString());''');source.write_text(s)

def eligible(apk):
    with stock_zip(apk) as z:
        entry,=[p for p in z.namelist() if p.endswith('/global-metadata.dat')];b=z.read(entry)
    table,n,chars,size=struct.unpack_from('<4I',b,8);assert n%8==0 and table+n<=chars and chars+size<=len(b);return {b[chars+o:chars+o+k].decode('ascii') for k,o in struct.iter_unpack('<II',b[table:table+n]) if re.fullmatch(b'[A-Za-z][A-Za-z0-9_]{0,47}',b[chars+o:chars+o+k])}
if __name__=='__main__':instrument(Path(sys.argv[1]),Path(sys.argv[2]))
