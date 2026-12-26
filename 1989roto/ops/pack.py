"""Make the public Pages ZIP from a release build, never from the source tree."""
import argparse
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def pack(out):
    site = ROOT / 'web/dist'
    meta = json.loads((site / 'updates/latest.json').read_bytes())
    v = meta['version']
    if not re.fullmatch(r'\d{2}\.[1-9]\d{0,2}', v) or meta['apk'] != f'downloads/1989.{v}.apk':
        raise ValueError('Invalid edition or APK path')
    files = set('index.html mods/index.html account/index.html admin/index.html app.js catalogue.json archive.css public-config.js CNAME .nojekyll art/1989-transparent.svg art/load-order.svg art/sigil.svg downloads/roto-mod-compiler.exe updates/latest.json'.split()) | {meta['apk']}
    from_site = ['downloads','downloads/android','downloads/windows','downloads/compiler','guide','guide/install','guide/authoring','guide/format','guide/testing','guide/publishing','guide/ai','guide/mobile-signing','mods/fast-intro','mods/performance-stats','mods/no-start-credits','mods/granny-spawn-selector','mods/granny-optimized','mods/better-controls','mods/textures','mods/double-saturation','creators/bufferclick','announcements','account/submissions','submit','moderation','moderation/submissions','admin/announcements/new','read']
    files |= {n+'/index.html' for n in from_site}|{'404.html','guide/1989-guide.txt','guide/ai/author-prompt.txt','guide/authoring/offline-guide.txt','art/fast-intro.svg','art/performance-stats.svg','art/no-start-credits.svg','art/granny-spawn-selector.svg','art/granny-optimized.svg','art/better-controls.svg','art/textures.svg','art/double-saturation.svg'}
    feed=json.loads((site/'catalogue.json').read_bytes());mirrors=feed['siteFiles']
    updates=feed['playerUpdates']+feed['siteUpdates']
    assert set(mirrors)=={r['id'] for r in updates}
    for card in feed['siteMods']:
        slug=card['slug'];assert re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',slug) and card['icon']==f'art/{slug}.svg'
        files.update({f'mods/{slug}/index.html',card['icon']})
    for row in updates:
        name=row['file'].rsplit('/',1)[-1]; h=row['sha256']
        if not re.fullmatch('[a-f0-9]{64}',h) or not re.fullmatch(r'[A-Za-z0-9-]{1,80}\.roto',name): raise ValueError('Invalid pack path')
        path=f'packs/{h}/{name}';assert mirrors[row['id']]=='/'+path
        data=(site/path).read_bytes();assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==h;files.add(path)
    # Include only JS chunks actually reachable from this build's entrypoint.
    todo = ['app.js']; visited = set()
    while todo:
        f = todo.pop()
        if f in visited: continue
        visited.add(f)
        for ref in re.findall(r'(?:from\s*|import\()"(\./[^"\n]+\.js)"', (site / f).read_text()):
            name = (Path(f).parent / ref).as_posix()
            if not re.fullmatch(r'assets/(?:account|chunk)-[A-Z0-9]+\.js', name): raise ValueError(f'Unexpected chunk: {name}')
            files.add(name); todo.append(name)
    actual = {p.relative_to(site).as_posix() for p in site.rglob('*') if p.is_file() or p.is_symlink()}
    if actual != files: raise ValueError(f'Unexpected or missing file: {sorted(actual ^ files)}')
    for name in files:
        p = site / name
        if not stat.S_ISREG(p.lstat().st_mode) or p.resolve().relative_to(site.resolve()).as_posix() != name: raise ValueError(name)
    apk = (site / meta['apk']).read_bytes()
    if len(apk) != meta['bytes'] or hashlib.sha256(apk).hexdigest() != meta['sha256']: raise ValueError('Wrong APK bytes')
    site_version = json.loads((ROOT/'web/package.json').read_text())['version']
    if not re.fullmatch(re.escape(v) + r'\.\d+',site_version): raise ValueError('Site version does not match manager edition')
    out.mkdir(parents=True,exist_ok=True); target = out / f'1989roto-{site_version}.zip'; tmp = target.with_suffix('.part')
    try:
        with zipfile.ZipFile(tmp,'w',allowZip64=False) as z:
            for name in sorted(files):
                i=zipfile.ZipInfo(name,(1989,1,1,0,0,0)); i.create_system=3; i.external_attr=0o100644 << 16
                z.writestr(i,(site/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() or set(z.namelist()) != files or any(z.read(n) != (site/n).read_bytes() for n in files): raise ValueError('ZIP read-back failed')
        tmp.replace(target)
    finally: tmp.unlink(missing_ok=True)
    digest=hashlib.sha256(target.read_bytes()).hexdigest();(out/'SHA256SUMS.txt').write_text(f'{digest}  {target.name}\n')
    print(f'{len(files)} public files · {target} · {target.stat().st_size} bytes · sha256 {digest}')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('output',type=Path);pack(ap.parse_args().output)
