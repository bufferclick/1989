"""Create a reviewed /mods/ release row from exact local .roto bytes, not a landing-page URL.
Emit inside the site at build time; legacy fingerprints describe verified pre-UUID releases.
"""
import hashlib,json,re,zipfile
from pathlib import Path
import compiler


def legacy_key(m):
    parts=[m[k] for k in ('id','version','title','creator','target')]
    parts+=['\t'.join((r['path'],str(r['bytes']),r['sha256'])) for r in sorted(m['files'],key=lambda r:r['path'])]
    return hashlib.sha256('\n'.join(parts).encode()).hexdigest()


def release(path,prior=(),tag="roto-compiler-26.14"):
    assert re.fullmatch(r"roto-(?:compiler|mods)-\d{2}\.\d{1,3}",tag) and re.fullmatch(r"[A-Za-z0-9-]{1,80}\.roto",path.name)
    raw=path.read_bytes();h=hashlib.sha256(raw).hexdigest()
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read('manifest.json'));bundle=z.comment.decode().removeprefix(compiler.BUNDLE_PREFIX)
        assert z.comment==(compiler.BUNDLE_PREFIX+bundle).encode() and compiler.BUNDLE.fullmatch(bundle)
        assert z.testzip() is None and set(z.namelist())=={'manifest.json',*(r['path'] for r in m['files'])}
        for row in m['files']:
            b=z.read(row['path']);assert (len(b),hashlib.sha256(b).hexdigest())==(row['bytes'],row['sha256'])
    old=[]
    for f in prior:
        with zipfile.ZipFile(f) as z:
            v=json.loads(z.read('manifest.json'));assert not z.comment and v['id']==m['id'] and v['target']==m['target'];old.append(legacy_key(v))
    return dict(id=m['id'],version=m['version'],bundleId=bundle,bytes=len(raw),sha256=h,file=f'https://github.com/bufferclick/1989/releases/download/{tag}/{path.name}',legacy=sorted(old))


def community_release(path, prior, listing, approved, mirror):
    """Publisher-side review only. Do not trust a mod's own owner, revision or URL."""
    assert re.fullmatch(r'[-_A-Za-z0-9]{20}',listing) and re.fullmatch('[0-9]{1,40}',approved['githubId'])
    assert type(approved['revision']) is int and approved['revision']>=1 and approved.get('publishedAt',0)>0
    assert re.fullmatch(r'https://karnlinks\.pages\.dev/[^\s\\]{1,2018}',approved['download'])
    tag,name=mirror.rsplit('/',2)[-2:];assert re.fullmatch(r'roto-(?:mods|compiler)-\d{2}\.\d{1,3}',tag) and name==path.name
    assert mirror==f'https://github.com/bufferclick/1989/releases/download/{tag}/{name}'
    row=release(path,prior,tag);row['community']={k:approved[k] for k in ('githubId','revision','download')};row['community']['listing']=listing
    return row

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('pack',type=Path);parser.add_argument('--prior',action='append',type=Path,default=[])
    parser.add_argument('--approved',type=Path,help='Public approved /catalog/<key> JSON from the moderator, never a draft');parser.add_argument('--listing');parser.add_argument('--mirror')
    a=parser.parse_args()
    if a.approved and a.listing and a.mirror:r=community_release(a.pack,a.prior,a.listing,json.loads(a.approved.read_text()),a.mirror)
    elif not any((a.approved,a.listing,a.mirror)):r=release(a.pack,a.prior)
    else:parser.error('A community release needs --listing, --approved and --mirror together.')
    print(json.dumps(r,indent=2))
