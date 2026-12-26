"""Make the one-action test input in the runner's temporary directory, never in a release or site."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'1989roto/tools'))
from compiler import write_archive

LABEL='Credit test wallet'
TITLE='Shop regression, By Device test, In use'

def build(directory):
    import json
    out=directory/'Shop-check.roto'
    meta=dict(id='test.shop-regression',title='Shop regression',creator='Device test',version='1.0',target='granny-legacy-android',bundleUuid='971e9366-d233-4087-be6b-20b522c05d42')
    spec=dict(title='Test wallet',buttons=[dict(label=LABEL,action='addGold',value=1000)])
    write_archive(out,meta,[('overlay/ui/menu.json',json.dumps(spec,separators=(',',':')).encode())]);return out
