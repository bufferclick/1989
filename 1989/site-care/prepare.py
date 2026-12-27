"""Build a bounded review kit from maintained text and digest-addressed public pack bytes.
No APK, other executable, Firebase secrets, arbitrary checkout, user profiles or remote code.
"""
from pathlib import Path
import argparse,base64,hashlib,json,re,subprocess,zipfile

HERE=Path(__file__).resolve().parent
SRC=HERE.parents[1]/'1989roto'

# Only layout files for the numbered-illustration change. In particular, leave the current
# account JS chunks, rules, Functions, downloads and previously published art untouched.
LAYOUT = {'index.html','mods/index.html','account/index.html','admin/index.html','archive.css',
          'web/public/archive.css','web/build.mjs','web/package.json','web/check/root.mjs','web/check/board-browser.mjs'}

PLAYER = {'index.html','mods/index.html','account/index.html','admin/index.html','app.js',
          'README.md','catalogue.json','ops/pack.py','web/page.html','web/check/root.mjs','web/src/first-party.js','web/check/returning.mjs','web/test/first-party.test.mjs','web/home.html','web/build.mjs','web/package.json','web/src/app.js','web/src/downloads.js','web/check/board-browser.mjs'}

EXTRA_ROUTES = 'downloads downloads/android downloads/windows downloads/compiler guide guide/install guide/authoring guide/format guide/testing guide/publishing guide/ai guide/mobile-signing mods/fast-intro mods/performance-stats mods/granny-spawn-selector mods/granny-optimized mods/better-controls mods/textures mods/double-saturation creators/bufferclick announcements account/submissions submit moderation moderation/submissions admin/announcements/new read'.split()
COLLECTION=json.loads((SRC/'web/src/collection.json').read_bytes())
assert all(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', r['slug']) for r in COLLECTION)
EXTRA_ROUTES.extend('mods/'+r['slug'] for r in COLLECTION)
PLAYER.update({'web/src/collection.json','web/src/unlisted.json'})
for r in COLLECTION:
    icon='art/'+r['slug']+'.svg';PLAYER.update({icon,'web/public/'+icon})
BOOK={'web/handbook/restore_project.py','web/handbook/export.mjs','web/handbook/book.mjs','web/handbook/author.py','web/handbook/field-notes.md','web/handbook/reference.json','web/handbook/source-volume.json'}
PLAYER.update(BOOK | {'web/src/appearance.js','web/src/guide-reader.js','web/check/reader-theme.mjs','guide/1989-guide.txt','guide/ai/author-prompt.txt','guide/authoring/offline-guide.txt','roto-mod-instructions.readme','web/check/submission.mjs','web/check/complete-guide.mjs','web/src/dom.js','web/src/account.js','functions/index.js','web/check/account-browser.mjs','web/check/account-emulators.mjs','ops/FIREBASE.md'})
PLAYER.update({n+'/index.html' for n in EXTRA_ROUTES} | {'404.html','archive.css','web/public/archive.css','art/fast-intro.svg','art/performance-stats.svg','web/public/art/fast-intro.svg','web/public/art/performance-stats.svg','web/src/catalog.js','web/src/disclosure.js','web/src/routes.js','web/serve.mjs','web/guide.mjs','functions/policy.js','functions/test/policy.test.js','functions/test/handlers-emulators.mjs'})
SUBMISSION_FILES = {'ops/SUBMISSIONS.md','ops/submission-status.py','ops/submissions.sh','functions/test/callable-http.mjs'}
COMMUNITY_FILES={'functions/registration.js','ops/community-rules.py','ops/community-status.py','ops/rule-history/pr21.snapshot.json','ops/rule-history/pr19.snapshot.json','ops/rule-history/pr18.snapshot.json','ops/rule-history/pr11.snapshot.json','ops/rule-history/pr12.snapshot.json','ops/rule-history/pr13.snapshot.json'}
PLAYER.update(COMMUNITY_FILES | {'database.rules.json','ops/profile-setup.sh','functions/profile-setup.js','functions/test/profile-setup.test.js','functions/test/upgrade-emulator-rules.mjs','web/src/community.js','web/src/hearts.js','web/src/moderation.js','web/check/rules.mjs','web/check/community-rules.mjs'})
PLAYER.update({'web/src/navigation.js','web/src/like-cache.js','web/src/stable-player.js','web/test/entry.test.mjs','web/src/publication.js','web/test/publication.test.mjs','web/check/prepared.mjs','web/src/mod-releases.json','web/src/legacy-stats.json','art/better-controls.svg','web/public/art/better-controls.svg','art/textures.svg','web/public/art/textures.svg','art/granny-optimized.svg','web/public/art/granny-optimized.svg','art/granny-spawn-selector.svg','web/public/art/granny-spawn-selector.svg','art/double-saturation.svg','web/public/art/double-saturation.svg'})
PLAYER.update(SUBMISSION_FILES | {'ops/test_pack.py','functions/package.json','functions/package-lock.json'})
RETIRED_PAGES={'art/pocket-menu.svg','web/public/art/pocket-menu.svg','mods/pocket-menu/index.html'}
# Only explicitly withdrawn first-party paths. The planner independently checks each
# blob against the audited inventory and refuses upstream modifications.
for row in json.loads((SRC/'web/src/unlisted.json').read_bytes()):
    slug,h,name=(row[k] for k in ('slug','sha256','filename'))
    assert re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',slug) and re.fullmatch('[a-f0-9]{64}',h) and re.fullmatch(r'[A-Za-z0-9-]+\.roto',name)
    RETIRED_PAGES.update({f'mods/{slug}/index.html',f'art/{slug}.svg',f'web/public/art/{slug}.svg',f'packs/{h}/{name}'})
def prepare(dist=SRC/'web/dist', *, layout_only=False, player_only=False):
    inventory=json.loads((HERE/'inventory.json').read_text())['files']
    before=set(inventory)
    # Retire only previously audited site chunks that this release replaced.
    guards={n:inventory[n] for n in ['downloads/roto-mod-compiler.exe','downloads/1989.26.6.apk','updates/latest.json','CNAME','web/public/art/1989-transparent.png']}
    files={}
    def add(n,p):
        assert not p.is_symlink() and p.is_file(); b=p.read_bytes();b.decode('utf-8');assert len(b)<(2500000 if n in {'web/handbook/source-volume.json','guide/1989-guide.txt','guide/authoring/offline-guide.txt','guide/ai/author-prompt.txt','roto-mod-instructions.readme'} else 600000) and b'\0' not in b and n not in files;files[n]=b
    for n in ['README.md','.firebaserc','_config.yml','database.rules.json','firebase.json','ops/FIREBASE.md','ops/bufferclick-role.sh','ops/profile-setup.sh','ops/rule-history/password-read-only.snapshot.json','ops/rule-history/pr4.snapshot.json','ops/pack.py','ops/test_pack.py','functions/package.json','functions/package-lock.json','functions/index.js','functions/grant-buffer.js','functions/profile-setup.js','functions/policy.js','functions/test/policy.test.js','functions/test/grant-buffer.test.js','functions/test/profile-setup.test.js','functions/test/upgrade-emulator-rules.mjs','functions/test/handlers-emulators.mjs']:
        add(n,SRC/n)
    for n in sorted(SUBMISSION_FILES | COMMUNITY_FILES):add(n,SRC/n)
    tracked=set(subprocess.check_output(['git','ls-files','-z','--','web'],cwd=SRC).decode().split('\0'))
    for pattern in ('web/build.mjs','web/guide.mjs','web/serve.mjs','web/package*.json','web/home.html','web/page.html','web/src/*.js','web/src/mod-releases.json','web/src/legacy-stats.json','web/src/collection.json','web/src/unlisted.json','web/public/*.css','web/public/public-config.js','web/public/art/*.svg','web/test/*.mjs','web/check/*.mjs'):
        for p in sorted(SRC.glob(pattern)):
            n=p.relative_to(SRC).as_posix()
            if n in tracked and n not in RETIRED_PAGES:add(n,p)
    for n in sorted(BOOK):add(n,SRC/n)
    add('roto-mod-instructions.readme',dist/'guide/1989-guide.txt')
    # Binary exception: only released .roto entries named and hashed by the source
    # register. Transport them as canonical base64 in the text-only review kit.
    packs={}
    for row in json.loads((SRC/'web/src/mod-releases.json').read_bytes())+COLLECTION:
        name=row['filename'] if 'filename' in row else row['file'].rsplit('/',1)[-1]; h=row['sha256']
        assert re.fullmatch(r'[A-Za-z0-9-]{1,80}\.roto',name) and re.fullmatch('[a-f0-9]{64}',h)
        path=f'packs/{h}/{name}'; p=dist/path
        assert not p.is_symlink() and p.stat().st_size==row['bytes']<=400000
        raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==h
        packs[path]=base64.b64encode(raw)
    chunks=set()
    for p in sorted(dist.rglob('*')):
        assert not p.is_symlink(), 'No symlinks in the public build'
        if not p.is_file():continue
        n=p.relative_to(dist).as_posix()
        if n in packs:files[n]=packs[n];continue
        if n in guards or n=='.nojekyll':continue
        assert n in {k+'/index.html' for k in EXTRA_ROUTES}|{'404.html','guide/1989-guide.txt','guide/ai/author-prompt.txt','guide/authoring/offline-guide.txt'} or re.fullmatch(r'(?:account/|admin/|mods/)?index\.html|catalogue\.json|archive\.css|app\.js|public-config\.js|art/[a-zA-Z0-9-]+\.svg|assets/(?:account|chunk)-[A-Z0-9]+\.js',n),n
        add(n,p)
        if n.startswith('assets/'):chunks.add(n)
    required={'index.html','account/index.html','admin/index.html','mods/index.html','app.js','archive.css','public-config.js','art/sigil.svg','art/1989-transparent.svg','art/load-order.svg'}
    assert len(chunks)==2 and required<=set(files), 'Incomplete public build'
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
    if layout_only:
        assert LAYOUT <= before and LAYOUT <= files.keys(), 'Layout patch requires the existing audited site'
        files={n:files[n] for n in LAYOUT}
        delete=set()
    if player_only:
        assert PLAYER <= files.keys(), f'Missing player review input: {sorted(PLAYER-files.keys())}'
        files={n:files[n] for n in PLAYER|chunks|packs.keys()};delete=set()  # Keep old chunks for already-open tabs.
    if not layout_only:delete.update(RETIRED_PAGES & before)  # only the retired site listing/art, never a user library
    assert not (set(files)&delete or set(guards)&delete), 'A retired path must not be written or protected'
    info={'retire':sorted(delete),'guard':guards,'files':{n:hashlib.sha256(files[n]).hexdigest() for n in sorted(files)}}
    with zipfile.ZipFile(HERE/'payload.zip','w') as z:
        for n,b in sorted(dict(files,**{'manifest.json':json.dumps(info,sort_keys=True).encode()}).items()):
            entry=zipfile.ZipInfo(n,(2000,1,1,0,0,0));entry.create_system=3;entry.external_attr=0o100644<<16;z.writestr(entry,b,zipfile.ZIP_DEFLATED,9)
    print(f'Packed {len(files)} reviewed source/runtime paths; {len(delete)} audited retirements, {len(guards)} protected inputs.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--dist',type=Path,default=SRC/'web/dist')
    parser.add_argument('--layout-only',action='store_true',help='Package only the reviewed header/layout update, no retirements')
    parser.add_argument('--player-only',action='store_true',help='Only player downloads/catalogue and their build sources')
    args=parser.parse_args(); prepare(args.dist,layout_only=args.layout_only,player_only=args.player_only)
