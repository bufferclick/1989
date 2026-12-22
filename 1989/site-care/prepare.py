"""Build a small embedded, text-only overlay from explicitly maintained sources and the public build.
No APK, other executable, Firebase secrets, arbitrary checkout, user profiles or remote code.
"""
from pathlib import Path
import hashlib,json,re,zipfile

HERE=Path(__file__).resolve().parent
SRC=HERE.parents[1]/'1989roto'

def prepare():
    inventory=json.loads((HERE/'inventory.json').read_text())['files']
    before=set(inventory)
    delete={n for n in before if n.startswith('publisher/') or n in {
      '.nojekyll', '1989-publisher-android-arm64.zip','downloads.html','publisher.html','field-clock.roto','roto-mod-compiler.exe',
      'web/build-publisher.mjs','web/downloads.template.html','web/public/downloads.html','art/1989-transparent.png'}}
    # A duplicate is retired only while its retained counterpart still has the audited bytes.
    guards={n:inventory[n] for n in ['downloads/roto-mod-compiler.exe','downloads/1989.26.6.apk','downloads/Legacy-Granny.roto','updates/latest.json','CNAME','web/public/art/1989-transparent.png']}
    assert inventory['roto-mod-compiler.exe']==guards['downloads/roto-mod-compiler.exe'] and inventory['art/1989-transparent.png']==guards['web/public/art/1989-transparent.png']
    files={}
    def add(n,p):
        assert not p.is_symlink() and p.is_file(); b=p.read_bytes();b.decode('utf-8');assert len(b)<600000 and b'\0' not in b and n not in files;files[n]=b
    for n in ['README.md','_config.yml','database.rules.json','firebase.json','ops/FIREBASE.md','ops/pack.py','ops/test_pack.py','functions/index.js','functions/policy.js','functions/test/policy.test.js','mods-src/legacy-granny/roto.json','mods-src/legacy-granny/overlay/menu/subtitle.txt']:
        add(n,SRC/n)
    for pattern in ('web/*.mjs','web/package*.json','web/home.html','web/page.html','web/src/*.js','web/public/*.css','web/public/public-config.js','web/public/art/*.svg','web/test/*.mjs','web/check/*.mjs'):
        for p in sorted(SRC.glob(pattern)):
            n=p.relative_to(SRC).as_posix()
            if n not in delete:add(n,p)
    dist=SRC/'web/dist'; chunks=set()
    for p in sorted(dist.rglob('*')):
        if not p.is_file():continue
        n=p.relative_to(dist).as_posix()
        if n in guards or n=='.nojekyll':continue
        assert re.fullmatch(r'(?:account/|admin/|mods/)?index\.html|archive\.css|app\.js|public-config\.js|art/[a-zA-Z0-9-]+\.svg|assets/(?:account|chunk)-[A-Z0-9]+\.js',n),n
        add(n,p)
        if n.startswith('assets/'):chunks.add(n)
    assert len(chunks)==2 and 'index.html' in files and 'app.js' in files
    delete|={n for n in before if re.fullmatch(r'assets/(?:account|chunk)-[A-Z0-9]+\.js',n) and n not in chunks}
    assert not (set(files)&delete or set(guards)&delete)
    assert b'apiKey: ""' in files['public-config.js'] and files['public-config.js']==files['web/public/public-config.js'], 'Ship only the blank public config template'
    info={'retire':sorted(delete),'guard':guards,'files':{n:hashlib.sha256(files[n]).hexdigest() for n in sorted(files)}}
    with zipfile.ZipFile(HERE/'payload.zip','w') as z:
        for n,b in sorted(dict(files,**{'manifest.json':json.dumps(info,sort_keys=True).encode()}).items()):
            entry=zipfile.ZipInfo(n,(2000,1,1,0,0,0));entry.create_system=3;entry.external_attr=0o100644<<16;z.writestr(entry,b,zipfile.ZIP_DEFLATED,9)
    print(f'Packed {len(files)} reviewed source/runtime paths; {len(delete)} audited retirements, {len(guards)} protected inputs.')

if __name__=='__main__':prepare()
