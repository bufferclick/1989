"""Bind every authored family, including other-host references, to an actual reviewed file.
Run on the source checkout. No network or image libraries are needed for the byte checks.
"""
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / '1989roto'
sys.path.insert(0, str(SOURCE/'tools'))
import compiler
from catalogue import legacy_key


def check():
    source = SOURCE/'mods-src'
    issued = json.loads((SOURCE/'web/src/mod-releases.json').read_bytes())
    collection = json.loads((SOURCE/'web/src/collection.json').read_bytes())
    registry = {r['id']: r for r in issued + collection}
    metas = [compiler.read_meta(p.parent) for p in source.glob('*/roto.json')]
    assert set(registry) == {m['id'] for m in metas} and len(registry) == len(issued) + len(collection)
    assert {r['bundleId'] for r in registry.values()} == {m['bundleUuid'] for m in metas}
    assert not any('pocket-menu' in r['id'] for r in registry.values())
    for m in metas:
        assert registry[m['id']]['bundleId'] == m['bundleUuid']
        assert m['version'] == registry[m['id']]['version'] or (m['id'], m['version']) == ('buffer.speedrun', '1.0')
    # Data-equivalent classic edition, never an older offer for the current speedrun family.
    assert compiler.read_parts(source/'classic-wake') == compiler.read_parts(source/'buffers-speedrun')
    references = (ROOT/'1989/mod-studio/app/src/main/java/app/buffer/n1989/studio/ReferencePacks.kt').read_text()
    originals = {'legacy-granny':'1989/mods/Legacy-Granny.roto','field-clock':'1989/android/app/src/test/resources/sample.roto',
                 'lantern-shift':'1989/picker-lab/Lantern-Shift.roto','left-middle':'1989/stock-lab/packs/Left-Middle.roto',
                 'low-middle':'1989/stock-lab/packs/Low-Middle.roto'}
    with tempfile.TemporaryDirectory() as tmp:
        for row in collection:
            slug, name = row['slug'], row['filename']
            assert re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', slug) and re.fullmatch(r'[A-Za-z0-9-]{1,80}\.roto',name)
            archive = ROOT/'1989/mods'/name
            raw = archive.read_bytes(); assert (len(raw),hashlib.sha256(raw).hexdigest()) == (row['bytes'],row['sha256'])
            rebuilt = Path(tmp)/name; compiler.make(source/slug,rebuilt)
            with zipfile.ZipFile(archive) as z, zipfile.ZipFile(rebuilt) as fresh:
                assert z.namelist()==fresh.namelist() and all(z.read(n)==fresh.read(n) for n in z.namelist())
                assert z.comment==fresh.comment==(compiler.BUNDLE_PREFIX+row['bundleId']).encode()
                m=json.loads(z.read('manifest.json'));assert (m['id'],m['version'],m['title'])==(row['id'],row['version'],row['title'])
                if slug in originals:
                    with zipfile.ZipFile(ROOT/originals[slug]) as old:
                        old_m=json.loads(old.read('manifest.json'));assert old_m['id']==m['id'] and not old.comment
                        assert old_m['files']==m['files'] and row['legacy']==[legacy_key(old_m)]
                else: assert not row['legacy']
                if row['category']=='Other': assert f'"{m["id"]}" to "{legacy_key(m)}"' in references
            assert (SOURCE/'web/public/art'/(slug+'.svg')).is_file()
    print(f'{len(registry)} authored families covered; {len(collection)} site packs match their sources, migration keys and reviewed bytes.')


if __name__ == '__main__': check()
