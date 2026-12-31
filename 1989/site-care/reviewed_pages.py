"""Read-only checks for one pinned companion review. A different head/PR needs a fresh owner ticket."""
import argparse,base64,hashlib,json,os,re,subprocess,time
from pathlib import Path
from deploy_pr6 import REPO,SOURCE,BRANCH,SITE,api,git,require,site_settings,live_bytes


def run(mode,number):
    editions={7:'26.10',8:'26.11',9:'26.12',10:'26.12',11:'26.12',12:'26.12',13:'26.13',14:'26.13',15:'26.14',16:'26.15',17:'26.16',18:'26.17',19:'26.18',20:'26.18',21:'26.18',22:'26.19',23:'26.22'};edition=editions[number];ticket=f'.github/website-deploy-pr{number}.txt'
    spec=json.loads(Path(__file__).with_name(f'pr{number}.json').read_text());base,head,tree=(spec[k] for k in ('base','head','tree'))
    require(spec['pr']==number and all(re.fullmatch('[a-f0-9]{40}',v) for v in (base,head,tree)), 'Unexpected review spec')
    if mode=='ticket':
        sha=os.environ['GITHUB_SHA'];before=os.environ['BEFORE'];expected=f'MERGE {REPO} PR {number} {head}\n'.encode()
        require((os.environ['GITHUB_REPOSITORY'],os.environ['GITHUB_REF'],os.environ['GITHUB_EVENT_NAME'],os.environ['GITHUB_ACTOR_ID'],os.environ['GITHUB_RUN_ATTEMPT'])==(SOURCE,'refs/heads/'+BRANCH,'push','266074872','1'), 'Expected a fresh owner approval')
        require(all(re.fullmatch('[a-f0-9]{40}',v) for v in (sha,before)) and git('rev-list','-1','--parents','HEAD').split()==[sha.encode(),before.encode()] and git('diff','--name-only','--no-renames','-z',before,sha)==ticket.encode()+b'\0' and git('ls-tree',sha,'--',ticket).startswith(b'100644 blob ') and git('show',sha+':'+ticket)==expected,'Expected only this exact deployment ticket')
        require(api('git/ref/heads/'+BRANCH,SOURCE)['object']['sha']==sha,'Superseded owner ticket')
    pr=api(f'pulls/{number}');c=api('git/commits/'+head);site_settings()
    require(pr['head']['sha']==head and pr['head']['ref']==BRANCH and pr['head']['repo']['full_name']==REPO and pr['base']['ref']=='main' and pr['base']['repo']['full_name']==REPO and c['tree']['sha']==tree and [x['sha'] for x in c['parents']]==[base],'Unexpected PR head/base/tree')
    if number == 19:
        from collection_pages import review
        review(base,head,tree)
    elif number==21:
        from collection_pages import review_curated
        review_curated(base,tree)
    elif number==22:
        from collection_pages import review_download
        review_download(base,tree)
    else:
        files=api(f'pulls/{number}/files?per_page=100')
        retired={'downloads/Legacy-Granny.roto','mods-src/legacy-granny/roto.json','mods-src/legacy-granny/overlay/menu/subtitle.txt'} if number==9 else set()
        require(spec['files']=={f['filename']:f['sha'] for f in files} and all(f['status'] in ('modified','added','removed') for f in files) and {f['filename'] for f in files if f['status']=='removed'}==retired,'Reviewed path/digest mismatch')
    if number == 20:
        require(pr['changed_files'] == 1 and spec['files'] == {'README.md': git('hash-object','1989roto/README.md').decode().strip()},
                'Expected only the local reviewed README')
    if mode!='live':
        require(pr['state']=='open' and not pr['draft'] and not pr['merged'] and pr['base']['sha']==base and api('git/ref/heads/main')['object']['sha']==base,'Companion review/base changed')
        print(f'Reviewed PR {number} {head}, Pages main:/.');return
    merge=pr['merge_commit_sha'];require(pr['merged'] and re.fullmatch('[a-f0-9]{40}',merge or ''),'Not merged');c=api('git/commits/'+merge)
    require(c['tree']['sha']==tree and [x['sha'] for x in c['parents']]==[base,head],'Wrong merged commit')
    if number==23:
        from check_caption_download import live as verify_download
        return verify_download(merge, spec['files'])
    if number in (19,20,21,22):
        from collection_pages import live
        return live(merge, tree, curated=(number>=21))
    def blob(n):return base64.b64decode(api('contents/'+n+'?ref='+merge)['content'])
    index=blob('mods/index.html');entry,=re.findall(rb'src="\.\./(app\.js\?v=[a-f0-9]{16})"',index)
    routes={'':blob('index.html'),'mods/':index,'mods/?edition='+edition:index,'account/':blob('account/index.html'),'admin/':blob('admin/index.html'),entry.decode():blob('app.js'),'catalogue.json':blob('catalogue.json')}
    require(json.loads(routes['catalogue.json'])['mods'][0]['title']=='Fast Intro mod' and entry.decode().endswith(hashlib.sha256(routes[entry.decode()]).hexdigest()[:16]),'Bad release identity')
    if number==8:
        mod=json.loads(routes['catalogue.json'])['mods'][0];require((mod['version'],mod['badge'])==('3.0','20×') and mod['download'].endswith('/roto-compiler-26.11/Fast-Intro.roto'),'Not the scoped intro download')
    if number in (9,10,11,12):
        feed=json.loads(routes['catalogue.json']);mods=feed['mods']
        require(not feed.get('preview') and [(v['slug'],v['github'],v['usesAI'],v['version']) for v in mods]==[('fast-intro','bufferclick',True,'3.1'),('performance-stats','bufferclick',True,'1.0')],'Wrong public catalogue')
        for name in ['mods/fast-intro/','mods/performance-stats/','creators/bufferclick/','guide/authoring/','guide/mobile-signing/','guide/ai/','downloads/android/','downloads/compiler/','submit/','announcements/']:
            routes[name]=blob(name+'index.html');require(b'href="#' not in routes[name], 'Fragment navigation')
        for mod in mods:
            u=f"https://github.com/{SOURCE}/releases/download/roto-compiler-26.12/{mod['filename']}"
            require(mod['download']==u and f'href="{u}"'.encode() in routes['mods/'+mod['slug']+'/'], 'Missing released mod download')
        for name in ['guide/ai/author-prompt.txt','guide/authoring/offline-guide.txt']:
            routes[name]=blob(name)
    if number in (10,11,12):
        for name in ['guide/','downloads/','downloads/windows/']:
            routes[name]=blob(name+'index.html')
        require(b'id="complete-ai-text"' in routes['guide/ai/'] and b'id="complete-ai-text"' in routes['guide/'] and b'data-chapter="publishing"' in routes['guide/authoring/'], 'Not the inline manuals')
        require(b'platform-android' in routes['downloads/'] and b'platform-windows' in routes['downloads/'] and b'Future release' in routes['downloads/windows/'], 'Missing platform marks or Windows status')
        style,=re.findall(rb'href="\.\./(archive\.css\?v=[a-f0-9]{16})"',index)
        routes[style.decode()]=blob('archive.css')
        chunks=set(re.findall(rb'\./(assets/(?:account|chunk)-[A-Z0-9]+\.js)',routes[entry.decode()]))
        require(len(chunks)==2, 'Missing compiled account or shared module')
        for name in chunks:routes[name.decode()]=blob(name.decode())
    if number in (11,12):
        routes['guide/publishing/']=blob('guide/publishing/index.html')
        for name in ['guide/','guide/authoring/','guide/publishing/','guide/authoring/offline-guide.txt',entry.decode()]:
            require(b'/ops/SUBMISSIONS.md' not in routes[name] and 'Signed in but can’t submit?'.encode() not in routes[name], 'Deployment instructions leaked into the creator guide or form')
    if number==12:
        for path in ['moderation/','moderation/submissions/','account/submissions/']:
            routes[path]=blob(path+'index.html')
        require(b'All submitted mods' in routes['moderation/submissions/'] and b'data-like-mod="fast-intro"' in routes['mods/fast-intro/'] and b'data-like-mod="performance-stats"' in routes['mods/performance-stats/'],'Missing reviewed community controls')
        require(b'submitOverlayV2' not in routes[entry.decode()], 'Unexpected legacy submission gate')
    if number in (13,14):
        f=json.loads(routes['catalogue.json']);expected=json.loads(Path('1989roto/web/src/mod-releases.json').read_text())
        require(f.get('updates')==expected and len(f['mods'])==len(expected)==4,'Wrong public mod update catalogue')
        for name in ['downloads/','downloads/android/','downloads/compiler/','guide/','guide/ai/','guide/authoring/']+['mods/'+m['slug']+'/' for m in f['mods']]:
            routes[name]=blob(name+'index.html')
        for m in f['mods']:require(m['download'].encode() in routes['mods/'+m['slug']+'/'],'Missing published mod link')
        require(b'1989-player-v26.13/1989.apk' in routes['downloads/android/'] and f'PR #{number}'.encode() in routes[''], 'Wrong public player or website edition')
    if number==15:
        feed=json.loads(routes['catalogue.json']);source=Path('1989roto/web/src')
        released=json.loads((source/'mod-releases.json').read_bytes());prior=json.loads((source/'legacy-stats.json').read_bytes())
        fast,stats,credits=released
        require(feed.get('updates')==[fast,prior] and feed.get('playerUpdates')==released and stats['bundleId']==prior['bundleId'] and
                [prior['version'],stats['version'],credits['version']]==['1.1','1.2','1.0'],'Unexpected 26.14 or legacy update catalogue')
        require([(r['slug'],r['download']) for r in feed['mods']]==list(zip(('fast-intro','performance-stats','no-start-credits'),[r['file'] for r in released])) and
                [(r['slug'],r.get('download')) for r in feed['preview']]==[('granny-spawn-selector',None)],'Expected three separate downloads and no selector download')
        for name in ('downloads/','downloads/android/','downloads/compiler/','guide/ai/', 'guide/authoring/',
                     'mods/fast-intro/','mods/performance-stats/','mods/no-start-credits/','mods/granny-spawn-selector/','mods/pocket-menu/','mods/double-saturation/'):
            routes[name]=blob(name+'index.html')
        require(b'PR #15' in routes[''] and b'1989-player-v26.14/1989.apk' in routes['downloads/android/'] and b'roto-compiler-26.14/roto-mod-compiler.exe' in routes['downloads/compiler/'],'Not the reviewed standalone downloads')
        for mod in feed['mods']:require(mod['download'].encode() in routes['mods/'+mod['slug']+'/'],'Wrong released mod link')
        name='guide/ai/author-prompt.txt';routes[name]=blob(name);require(routes[name]==Path('1989roto/Ai knowledge.readme').read_bytes(),'Not the matching author guide')
        require(b'Download not available yet.' in routes['mods/granny-spawn-selector/'] and b'Granny-Spawn-Selector.roto"' not in routes['mods/granny-spawn-selector/'],'Unreleased selector offered')
    if number==16:
        feed=json.loads(routes['catalogue.json']);source=Path('1989roto/web/src');rows=json.loads((source/'mod-releases.json').read_bytes())
        fast,stats,credits,rooms=rows;prior=json.loads((source/'legacy-stats.json').read_bytes())
        require(feed['playerUpdates']==rows and feed['updates']==[fast,prior] and stats['bundleId']==prior['bundleId'] and
                (prior['version'],stats['version'],stats['requiresPlayer'],credits['requiresPlayer'],rooms['version'],rooms['requiresPlayer'])==('1.1','1.2','26.14','26.14','1.1','26.15'),'Wrong per-player mod editions')
        require(not feed['preview'] and [m['download'] for m in feed['mods']]==[r['file'] for r in rows],'Expected four released packs')
        for name in ['downloads/','downloads/android/','downloads/compiler/','guide/ai/','guide/authoring/']+['mods/'+m['slug']+'/' for m in feed['mods']]:
            routes[name]=blob(name+'index.html')
        require(b'PR #16' in routes[''] and b'1989-player-v26.15/1989.apk' in routes['downloads/android/'] and b'roto-compiler-26.15/roto-mod-compiler.exe' in routes['downloads/compiler/'],'Incorrect downloads')
        for m in feed['mods']:require(b'href="'+m['download'].encode()+b'"' in routes['mods/'+m['slug']+'/'],'Missing released pack')
        require(b'2 pixels right' in routes['mods/performance-stats/'] and b'1 Basement' in routes['mods/granny-spawn-selector/'],'Missing mod instructions')
        name='guide/ai/author-prompt.txt';routes[name]=blob(name);require(routes[name]==Path('1989roto/Ai knowledge.readme').read_bytes(),'Guide mismatch')
    if number in (17,18):
        feed=json.loads(routes['catalogue.json']);mods=feed['mods']+feed.get('standalone',[]);rows=json.loads(Path('1989roto/web/src/mod-releases.json').read_bytes())
        require(feed['playerUpdates']==rows and [m['download'] for m in mods]==[r['file'] for r in rows], 'Unexpected change to public packs')
        for n in ['guide/','guide/ai/','guide/authoring/','downloads/android/','downloads/compiler/','creators/bufferclick/']+['mods/'+m['slug']+'/' for m in mods]:routes[n]=blob(n+'index.html')
        text=subprocess.check_output(['node','1989roto/web/handbook/export.mjs']);guide=routes['guide/']
        for n in ['guide/1989-guide.txt','guide/ai/author-prompt.txt','guide/authoring/offline-guide.txt']:
            routes[n]=blob(n);require(routes[n]==text, 'Reviewed/downloaded guide differs at '+n)
        require(b'Download entire guide as .txt' in guide and b'id="ch-music"' in guide and b'id="ch-src-slots"' in guide and f'PR #{number}'.encode() in guide,'Incomplete unified guide')
        require(f'1989-player-v{edition}/1989.apk'.encode() in routes['downloads/android/'] and b'roto-compiler-26.15/roto-mod-compiler.exe' in routes['downloads/compiler/'],'Wrong APK or EXE')
        require(all(not re.search(rb'made (using|with) generative ai|class="ai-badge"',b,re.I) for b in routes.values()),'Former generated disclosure still exposed')
        if number==18:
            go=json.loads(Path('1989/checks/results/mod-studio/v26.17/granny-optimized-release.json').read_bytes())['catalogue']
            old=json.loads(Path('1989roto/web/src/legacy-stats.json').read_bytes())
            require(len(feed['mods'])==4 and not feed['preview'] and [m['id'] for m in feed['standalone']]==[go['id']] and rows[-1]==go and feed['updates']==[rows[0],old] and go['requiresPlayer']=='26.17','Wrong standalone or legacy compatibility feed')
            require(b'href="'+go['file'].encode()+b'"' in routes['mods/granny-optimized/'] and b'Requires 1989 player 26.17' in routes['mods/granny-optimized/'],'Missing verified standalone download or requirement')
            routes['art/granny-optimized.svg']=blob('art/granny-optimized.svg')
            require(guide.count(b'<section class="manual-chapter"')==40 and b'aria-label="Guide chapters"' in guide and b'id="book-contents"' in guide and b'Can an AI make any mod from this book?' in text,'Missing offline or navigable documentation')
            require(all(b'id="site-theme"' in routes[k] for k in ('','mods/','account/','guide/','downloads/android/')),'Appearance control missing from a site route')
            style,=re.findall(rb'href="\.\./(archive.css\?v=[a-f0-9]{16})"',guide);routes[style.decode()]=blob('archive.css');require(style.decode().endswith(hashlib.sha256(routes[style.decode()]).hexdigest()[:16]),'Wrong stylesheet revision')
    if number in (14,15,16,17,18):
        require(b'data-player-edition' in routes[''] and b'data-player-apk' in routes['downloads/android/'] and b'id="site-routes"' in index,'Missing stable edition or shell')
        for name in set(re.findall(rb'\./(assets/(?:account|chunk)-[A-Z0-9]+\.js)',routes[entry.decode()])):routes[name.decode()]=blob(name.decode())
    end=time.monotonic()+560
    while time.monotonic()<end:
        status=api('pages/builds/latest');require(not(status['commit']==merge and status['status'] in ('errored','error','failed')),'Pages build failed')
        if status['commit']==merge and status['status']=='built':
            try:
                if all(live_bytes(route)==b for route,b in routes.items()):
                    print(f'::notice title=Verified live Pages deployment::{SITE} PR #{number} {merge}, {len(routes)} public responses match the reviewed tree',flush=True);return
            except (subprocess.CalledProcessError,subprocess.TimeoutExpired):pass
        time.sleep(8)
    raise RuntimeError('Pages did not serve the exact reviewed edition in time')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['ticket','preview','live']);p.add_argument('number',type=int,choices=[7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23]);args=p.parse_args();run(args.mode,args.number)
