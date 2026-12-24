"""Read a lossless, unscaled luminance crop from a verified game-upgrade screenshot."""
import argparse,base64,hashlib,io,json
from pathlib import Path
from PIL import Image
from upgrade_game import font_ink
from upgrade_pair import edition_code


def review(receipt,folder,shot):
    record=json.loads(receipt.read_bytes())['game']
    assert json.loads((folder/'joined-upgrade.json').read_bytes())==record
    file=folder/(shot+'-meter.png');source=hashlib.sha256(file.read_bytes()).hexdigest()
    assert source==record['screens'][file.name]
    if shot in ('old','new'):
        assert font_ink(file,shot=='old' and edition_code(record['previous'])<26014)==record['fonts'][shot]
    # Full width of the older 13sp label, including the ms unit.
    box=(5,665,292,717)
    with Image.open(file) as im:
        assert im.size==(1440,720);buf=io.BytesIO();im.crop(box).convert('L').save(buf,'PNG')
    crop=buf.getvalue();payload=base64.b64encode(crop).decode();assert len(payload)<=8*2700
    print('::notice title=Meter crop source::'+json.dumps(dict(shot=shot,source=source,box=box,sha256=hashlib.sha256(crop).hexdigest())))
    for off in range(0,len(payload),2700):
        print(f'::notice title=Meter crop {shot}::{off} '+payload[off:off+2700])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('receipt',type=Path);p.add_argument('folder',type=Path);p.add_argument('shot',choices=['old','new','new-gameplay']);a=p.parse_args();review(a.receipt,a.folder,a.shot)
