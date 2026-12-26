"""Check all curated player downloads separately from the historical on-site updater input.
Run before building Pages, with read-only release metadata and anonymous HTTPS asset downloads.
"""
import hashlib,json,re,subprocess,tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];REPO='bufferclick/1989';BASE=f'https://github.com/{REPO}/releases/download/'
FILES={'player':'1989.apk','compiler':'roto-mod-compiler.exe','intro':'Fast-Intro.roto','stats':'Performance-Stats.roto'}

def targets(text):
    if f"const releases = '{BASE}';" not in text:raise ValueError('Wrong first-party release origin')
    rows=re.findall(r"^  ([a-z][A-Za-z]*): releases \+ '([a-zA-Z0-9.-]+)/([a-zA-Z0-9.-]+)',$",text,re.M)
    match=re.search(r"^export const playerEdition = '(\d{2}\.\d{1,3})';$",text,re.M)
    if not match:raise ValueError('Missing player edition')
    if text.count("  guide: '/guide/1989-guide.txt',\n")!=1:
        raise ValueError('Guide download must use the complete on-site text checked by check_manual.py')
    edition=match[1];files=dict(FILES)
    compiler=re.search(r"^export const compilerEdition = '(\d{2}\.\d{1,3})';$",text,re.M)
    compiler=compiler[1] if compiler else edition
    # Desktop maintenance does not reissue the compiler-era .roto files.
    packs=re.search(r"^export const packEdition = '(\d{2}\.\d{1,3})';$",text,re.M)
    packs=packs[1] if packs else compiler
    if tuple(map(int,packs.split('.'))) >= (26,15):files.update(selector='Granny-Spawn-Selector.roto')
    if tuple(map(int,packs.split('.'))) >= (26,14):files.update(credits='No-Start-Credits.roto')
    if packs=='26.13':files.update(menu='Pocket-Menu.roto',saturation='Double-Saturation.roto')
    if packs=='26.11':del files['stats']  # No public compatible meter yet; never invent its release URL.
    if tuple(map(int,edition.split('.'))) >= (26,17):  # Issued independently of the compiler, never offer on the legacy player feed.
        files['optimized']='GrannyOptimized.roto'
    new=tuple(map(int,edition.split('.'))) >= (26,18)
    if new:files.update(controls='Better-Controls.roto',textures='TEXTURES.roto',legacyCredits='No-Start-Credits.roto')
    if len(rows)!=len(files) or {k:n for k,_,n in rows}!=files:raise ValueError('Mismatch between edition and published downloads')
    players={'1989-player-v'+edition}
    if tuple(map(int,edition.split('.'))) < (26,12):players.add('1989-player-preview-v'+edition)
    for k,t,n in rows:
        if t not in (players if k=='player' else {'roto-mods-26.18'} if new and k in ('controls','textures','credits') else {'roto-mods-26.17'} if k=='optimized' else {'roto-compiler-'+(compiler if k=='compiler' else packs)}):raise ValueError('Unexpected release tag: '+t)
    return rows

class UnverifiedReleases(ValueError):
    pass


def release_metadata(rows):
    # A candidate's URLs can be prepared before publication. Report *all* tags
    # that could not be verified without leaking CLI diagnostics or signing URLs.
    tags={};blocked=[]
    for tag in dict.fromkeys(tag for _,tag,_ in rows):
        response=subprocess.run(['gh','api',f'repos/{REPO}/releases/tags/{tag}'],capture_output=True,text=True,timeout=40)
        if response.returncode:
            status=re.search(r'HTTP [1-5][0-9]{2}',response.stderr)
            names=', '.join(name for _,t,name in rows if t==tag)
            blocked.append(f'{tag} ({status[0] if status else "metadata unavailable"}): {names}')
        else:tags[tag]=json.loads(response.stdout)
    if blocked:raise UnverifiedReleases('First-party downloads not verified; site publication blocked. '+'; '.join(blocked))
    return tags


def published_pack(tag, name):
    # The development tree now carries No Start Credits 1.1. The site still
    # advertises the compatible, issued 1.0 on the 26.15 compiler tag. Verify
    # that exact file as well as the GitHub release and catalogue digests.
    if (tag,name)==('roto-compiler-26.15','No-Start-Credits.roto'):
        return ROOT/'1989/mod-studio/ci/fixtures/public-26.17'/name
    return ROOT/'1989/mods'/name


def run():
    from check_collection import check
    check()  # These assets are published on Pages, not in an invented GitHub release.
    rows=targets((ROOT/'1989roto/web/src/downloads.js').read_text());tags=release_metadata(rows);sha=lambda b:hashlib.sha256(b).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        packs={}
        for tag in {t for _,t,_ in rows if t.startswith('roto-mods-') and t!='roto-mods-26.17'}:
            import sys
            sys.path.insert(0,str(ROOT/'1989/mod-studio/publish'))
            from release_mods import public_file, MANIFEST
            raw=public_file(tags[tag],tag,MANIFEST,Path(tmp)/MANIFEST,256<<10);feed=json.loads(raw)
            assert (feed['schema'],feed['channel'],feed['tag'])==(1,'stable',tag)
            packs[tag]=feed['playerUpdates']
        for k,tag,name in rows:
            rel=tags[tag];assert rel['tag_name']==tag and rel['draft'] is False;asset,=[v for v in rel['assets'] if v['name']==name]
            url=BASE+tag+'/'+name;size=asset['size'];assert 0<size<=(220 if k=='compiler' else 32)*1024**2 and asset['browser_download_url']==url and asset['state']=='uploaded'
            f=Path(tmp)/name;subprocess.run(['curl','--fail','--silent','--show-error','--location','--proto','=https','--proto-redir','=https','--retry','2','--max-time','120','--max-filesize',str(size),'--output',f,url],check=True);data=f.read_bytes();digest=sha(data);assert len(data)==size and asset['digest']=='sha256:'+digest
            if k=='player':
                edition=tag.split('-v')[-1];local=ROOT/f'1989/checks/results/mod-studio/v{edition}/record.json'
                if local.is_file():record=json.loads(local.read_bytes())['manager']
                else:
                    from release_mods import check_player_proof, public_file
                    proof=json.loads(public_file(rel,tag,'tested-player.json',Path(tmp)/'tested-player.json',128<<10));check_player_proof(proof);record=proof['manager']
                preview='-preview-v' in tag;pkg='app.buffer.n1989.player'+('.preview'+edition.replace('.','') if preview else '')
                assert rel['prerelease']==preview and (record['versionName'],record['package'],record['bytes'],record['sha256'])==(edition,pkg,size,digest)
            elif tag in packs:
                row,=[r for r in packs[tag] if r['file']==url];listing=json.loads((ROOT/'1989roto/web/src/mod-releases.json').read_bytes())
                assert not rel['prerelease'] and [r for r in listing if r['id']==row['id']]==[row]
                assert (row['bytes'],row['sha256'],row['requiresPlayer'])==(size,digest,'26.18') and data==published_pack(tag,name).read_bytes()
            elif k=='optimized':
                receipt=json.loads((ROOT/'1989/checks/results/mod-studio/v26.17/granny-optimized-release.json').read_bytes())
                row=receipt['catalogue'];assert row in json.loads((ROOT/'1989roto/web/src/mod-releases.json').read_bytes()) and not rel['prerelease']
                assert (row['file'],row['bytes'],row['sha256'],row['requiresPlayer'])==(url,size,digest,'26.17') and data==(ROOT/'1989/mods'/name).read_bytes()
            else:
                edition=tag.removeprefix('roto-compiler-');checked=json.loads((ROOT/f'1989/checks/results/compiler/{edition}/release.json').read_text())['assets'][name]
                assert not rel['prerelease'] and (checked['size'],checked['digest'],checked['browser_download_url'])==(size,'sha256:'+digest,url)
                if k=='compiler':assert data.startswith(b'MZ')
                if k=='legacyCredits':assert data==published_pack(tag,name).read_bytes()
                if edition!='26.11':
                    if k in ('intro','stats','menu','saturation','credits','selector'):
                        assert data==published_pack(tag,name).read_bytes()
                        if tuple(map(int,edition.split('.'))) >= (26,13):
                            row,=[v for v in json.loads((ROOT/'1989roto/web/src/mod-releases.json').read_text()) if v['file']==url];assert (row['bytes'],row['sha256'])==(size,digest)
            print(f'Verified public {k}: {url} · {size} bytes · {digest}',flush=True)

if __name__=='__main__':
    try:run()
    except UnverifiedReleases as e:
        print('::error title=Unverified release downloads::'+str(e),flush=True);raise SystemExit(1)
