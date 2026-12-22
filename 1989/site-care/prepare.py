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
    # The previous cleanup was merged. Retire only the two audited chunks replaced by this build.
    guards={n:inventory[n] for n in ['downloads/roto-mod-compiler.exe','downloads/1989.26.6.apk','downloads/Legacy-Granny.roto','updates/latest.json','CNAME','web/public/art/1989-transparent.png']}
    files={}
    def add(n,p):
        assert not p.is_symlink() and p.is_file(); b=p.read_bytes();b.decode('utf-8');assert len(b)<600000 and b'\0' not in b and n not in files;files[n]=b
    for n in ['README.md','_config.yml','database.rules.json','firebase.json','ops/FIREBASE.md','ops/pack.py','ops/test_pack.py','functions/index.js','functions/grant-buffer.js','functions/policy.js','functions/test/policy.test.js','functions/test/handlers-emulators.mjs','mods-src/legacy-granny/roto.json','mods-src/legacy-granny/overlay/menu/subtitle.txt']:
        add(n,SRC/n)
    for pattern in ('web/build.mjs','web/serve.mjs','web/package*.json','web/home.html','web/page.html','web/src/*.js','web/public/*.css','web/public/public-config.js','web/public/art/*.svg','web/test/*.mjs','web/check/*.mjs'):
        for p in sorted(SRC.glob(pattern)):
            n=p.relative_to(SRC).as_posix()
            if n in before:add(n,p)
    dist=SRC/'web/dist'; chunks=set()
    for p in sorted(dist.rglob('*')):
        if not p.is_file():continue
        n=p.relative_to(dist).as_posix()
        if n in guards or n=='.nojekyll':continue
        assert re.fullmatch(r'(?:account/|admin/|mods/)?index\.html|archive\.css|app\.js|public-config\.js|art/[a-zA-Z0-9-]+\.svg|assets/(?:account|chunk)-[A-Z0-9]+\.js',n),n
        add(n,p)
        if n.startswith('assets/'):chunks.add(n)
    assert len(chunks)==2 and 'index.html' in files and 'app.js' in files
    delete={n for n in before if re.fullmatch(r'assets/(?:account|chunk)-[A-Z0-9]+\.js',n) and n not in chunks}
    assert not (set(files)&delete or set(guards)&delete)
    # The operator supplied Web SDK identifiers. Accept only the bounded public config literal, never OAuth secrets or arbitrary JS.
    assert files['public-config.js']==files['web/public/public-config.js']
    js=files['public-config.js'].decode();literal=re.fullmatch(r'/\*[^*]*\*/\s*window\.ROTO_CONFIG = Object\.freeze\(\{(.*?)\}\);\s*',js,re.S)
    assert literal, 'Expected a literal public web config'
    cfg=json.loads('{'+re.sub(r'(?m)^(\s*)([a-zA-Z]+):',r'\1"\2":',literal[1])+'}')
    assert set(cfg)=={'apiKey','authDomain','databaseURL','projectId','storageBucket','messagingSenderId','appId','region'}
    assert cfg['projectId']=='modsfor1989' and cfg['authDomain']=='modsfor1989.firebaseapp.com' and cfg['region']=='europe-west1'
    assert cfg['databaseURL']=='https://modsfor1989-default-rtdb.europe-west1.firebasedatabase.app' and cfg['storageBucket']=='modsfor1989.firebasestorage.app'
    assert re.fullmatch(r'AIza[\w-]{35}',cfg['apiKey']) and re.fullmatch(r'\d+',cfg['messagingSenderId']) and re.fullmatch(r'1:'+cfg['messagingSenderId']+r':web:[0-9a-f]+',cfg['appId'])
    info={'retire':sorted(delete),'guard':guards,'files':{n:hashlib.sha256(files[n]).hexdigest() for n in sorted(files)}}
    with zipfile.ZipFile(HERE/'payload.zip','w') as z:
        for n,b in sorted(dict(files,**{'manifest.json':json.dumps(info,sort_keys=True).encode()}).items()):
            entry=zipfile.ZipInfo(n,(2000,1,1,0,0,0));entry.create_system=3;entry.external_attr=0o100644<<16;z.writestr(entry,b,zipfile.ZIP_DEFLATED,9)
    print(f'Packed {len(files)} reviewed source/runtime paths; {len(delete)} audited retirements, {len(guards)} protected inputs.')

if __name__=='__main__':prepare()
