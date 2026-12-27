"""Bind each published family to an actual reviewed file; keep historical examples out of the feed.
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


def check():
    source = SOURCE/'mods-src'
    issued = json.loads((SOURCE/'web/src/mod-releases.json').read_bytes())
    collection = json.loads((SOURCE/'web/src/collection.json').read_bytes())
    registry = {r['id']: r for r in issued + collection}
    metas = [compiler.read_meta(p.parent) for p in source.glob('*/roto.json')]
    unlisted = json.loads((SOURCE/'web/src/unlisted.json').read_bytes())
    historical = {row['id'] for row in unlisted}
    # Locally importable development examples have no public release or old bookmark.
    drafts = {'buffer.custom-music', 'buffer.unlock-all'}
    assert not drafts.intersection(set(registry) | historical) and historical.isdisjoint(registry)
    assert set(registry) | historical | drafts == {m['id'] for m in metas}
    assert len(registry) == len(issued) + len(collection) and len(historical) == len(unlisted)
    assert not any('pocket-menu' in r['id'] for r in registry.values())
    for m in metas:
        if m['id'] in historical or m['id'] in drafts:continue  # author example, not a publication
        assert registry[m['id']]['bundleId'] == m['bundleUuid']
        assert m['version'] == registry[m['id']]['version'] or (m['id'], m['version']) == ('buffer.speedrun', '1.0')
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
                assert not row['legacy'], 'Site-only adoption requires a reviewed predecessor'
                m=json.loads(z.read('manifest.json'));assert (m['id'],m['version'],m['title'])==(row['id'],row['version'],row['title'])
            assert (SOURCE/'web/public/art'/(slug+'.svg')).is_file()
    print(f'{len(registry)} published families covered; {len(collection)} site packs match their sources and reviewed bytes.')


if __name__ == '__main__': check()
