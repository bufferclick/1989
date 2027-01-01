"""Publish exactly one reviewed APK. Run only from the phone release job.

Do not rebuild/re-sign, publish the artifact ZIP, replace an asset or spend a daily-manager tag.
The explicit receipt is updated only after the Android device job and screen review have passed.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from upgrade_pair import POPULATED_FROM, mod_update_badge, edition_code

REPO = 'bufferclick/1989'
BRANCH = 'arena/8537d727-captest'
NAME = '1989.apk'
HERE = Path(__file__).resolve().parent


def gh(*args):
    return subprocess.check_output(['gh', *args], text=True).strip()


def api(path):
    return json.loads(gh('api', f'repos/{REPO}/{path}'))


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def require_public_repository():
    repo = json.loads(gh('api', 'repos/' + REPO))
    check(repo.get('full_name') == REPO and repo.get('visibility') == 'public' and repo.get('private') is False,
          'Player releases must be public; not creating a release')


def sha(data):
    return hashlib.sha256(data).hexdigest()



def check_standalone_player(data, *, requires_visual=False, edition=None):
    with zipfile.ZipFile(io.BytesIO(data)) as app:
        entries=app.namelist()
        check('AndroidManifest.xml' in entries and len(entries)==len(set(entries)) and
              not any(p.lower().endswith(('.roto','.1989project','.apk','.p12','.jks','.keystore')) for p in entries),
              'The player download must not contain mods, projects, another APK or signing keys')

        for member in entries:
            if re.fullmatch(r'classes(?:[1-9][0-9]*)?[.]dex',member):
                check(b'SigningHeapProbe' not in app.read(member), 'A memory-pressure fixture cannot be published')

        # These markers are compiled only in disposable device fixtures. An
        # accidentally instrumented host is not a stable game, even if the
        # outer manager has the right package name and verified signature.
        host='assets/frame-meter.bin'
        if host in entries:
            limit=98304 if edition is None or edition_code(edition)<26023 else int((HERE.parents[1]/'performance-lab/android/host-max-bytes.txt').read_text())
            check(0<app.getinfo(host).file_size<=limit<=122880, 'Game host outside its packaging budget')
            host_bytes=app.read(host)
            check(not any(marker in host_bytes for marker in (b'RotoTestOptions',b'RotoTestWait',b'RotoTestPanel')),
                  'A non-shipping game observer cannot be published')

        if requires_visual or 'assets/textures.json' in entries:
            path='assets/textures.json'
            check(path in entries and 0<app.getinfo(path).file_size<=2*1024*1024,'Missing ordinary visual recipe')
            spec=json.loads(app.read(path));check(spec.get('schema')==1 and spec.get('observer') is False and not any(n.lower().endswith('.glb') for n in entries),'A non-shipping visual fixture cannot be published')


def check_stable_predecessor(version, signer, folder, expected=None):
    """Do not publish an apparently newer in-place update if a prior stable owner key differs."""
    prefix = '1989-player-v'
    code = lambda v: tuple(map(int, v.split('.')))
    old = []
    for item in api('git/matching-refs/tags/' + prefix):
        match = re.fullmatch(r'refs/tags/1989-player-v([0-9]{2}[.][1-9][0-9]{0,2})', item['ref'])
        if match:
            old.append(match[1])
    if not old:
        check(expected is None, 'No stable predecessor for this handoff')
        return  # First stable issuance is explicitly separate from V3 and the previews.
    previous = max(old, key=code)
    check(expected is None or expected == previous, 'The public predecessor changed during verification')
    check(code(previous) < code(version), 'Stable release must advance the installed version')
    tag = prefix + previous
    rel = api('releases/tags/' + tag)
    asset, = [a for a in rel['assets'] if a['name'] == 'latest.json']
    url = f'https://github.com/{REPO}/releases/download/{tag}/latest.json'
    check(not rel['draft'] and not rel['prerelease'] and rel['tag_name'] == tag and asset['state']=='uploaded'
          and 0<asset['size']<=8192 and asset['browser_download_url']==url, 'Previous stable update record missing')
    f = folder/'previous.json'
    subprocess.run(['curl','--fail','--silent','--show-error','--location','--proto','=https','--proto-redir','=https',
                    '--max-filesize','8192','--retry','2','--output',f,url], check=True)
    data=f.read_bytes();check(len(data)==asset['size'] and 'sha256:'+sha(data)==asset['digest'], 'Prior stable record differs')
    record=json.loads(data)
    check((record['package'],record['version'],record['channel'],record['signerSha256']) ==
          ('app.buffer.n1989.player',previous,'stable',signer), 'Stable player key changed. Restore the original owner backup; no tag created.')

def has_library_art(version):
    return tuple(map(int,version.split('.'))) >= (26,15)


def check_room_proof(room, manager, source, run, pack):
    # An old preview with the same mod title is not proof for a new player APK.
    check((room['source'],room['run'],room['host'],room['playerVersion'],room['playerSha256']) ==
          (source,run,manager['package'],manager['versionName'],manager['sha256']) and
          room['emptyBeforeImport'] is True and (room['bytes'],room['sha256']) == (len(pack),sha(pack)),
          'Selector did not use the selected player and separate pack')
    on,off=room['enabled'],room['disabled']
    gss=room.get('selector')=='GSS';handles=room.get('handleStopAndX',[])
    selected=[['Granny: Bedroom','Grandpa: Sewer area'],['Granny: Basement','Grandpa: Upper floor'],['Granny: Middle floor','Grandpa: Garage'],['Granny: Living room','Grandpa: Backyard · playhouse']]
    if room.get('roomMap') is not None or edition_code(manager['versionName'])>26023:
        check(gss and room.get('roomMap')=='mobile-1.3.3/landmarks','Unrecognized stock spawn table')
        selected=[['Granny: Bedroom','Grandpa: Near old house door'],['Granny: Basement','Grandpa: Near upstairs bedrooms'],['Granny: Middle floor','Grandpa: Near garage car'],['Granny: Living room','Grandpa: Near backyard playhouse']]
    if edition_code(manager['versionName'])>=26020:
        summary='All logical banks match built-in menus and quiet boot'
        verified=(on['verified']==summary+' plus the observer-free selector' and off['verified']==summary+'; no selector' and
                  all(r.get('banks')==16 and re.fullmatch('[0-9a-f]{64}',r.get('logicalSha256','')) for r in (on,off)) and on['logicalSha256']!=off['logicalSha256'])
    else:verified=(on['verified']=='Three installed banks byte-exact, no observer' and off['verified']=='Entire installed bundle identical to stock')
    check(on['package']==off['package']=='app.buffer.n1989.grannylegacy.modded' and len(on['signer'])==1 and on['signer']==off['signer'] and on['apk']!=off['apk'] and
          verified and on['bundleSha256']!=off['bundleSha256'] and
          (room.get('roomSelections')==selected and room.get('coldRestored')==selected[-1] if gss else [n for n,_ in handles]==[3,1,4,2] and all(b[1]-a[1]>25 for a,b in zip(sorted(handles),sorted(handles)[1:]))) and
          [r['stop'] for r in room['playedStops']]==[3,1,4,2] and
          all(re.fullmatch('[0-9a-f]{64}',r[k]) for r in room['playedStops']+[room['restoredPlay']] for k in ('hudSha256','pauseSha256')),
          'Selector playthroughs or disabled-game restore missing')
    if not gss and tuple(map(int,manager['versionName'].split('.'))) >= (26,17):
        captions=room.get('captionSha256') or [];check(len(set(captions))==len(captions)==4 and all(re.fullmatch('[0-9a-f]{64}',h) for h in captions),'Four distinct room captions required')
    if tuple(map(int,manager['versionName'].split('.'))) >= (26,18):
        stock=room.get('stockControl');check(isinstance(stock,dict),'No stock title control')
        scores=stock.get('scores')
        check(type(stock.get('attempt')) is int and stock['attempt'] in (1,2) and isinstance(scores,list) and len(scores)==4 and all(type(v) in (int,float) and .76<v<=1 for v in scores) and
              isinstance(stock.get('sha256'),str) and re.fullmatch(r'[a-f0-9]{64}',stock['sha256']), 'Missing visible unmodified control before playing')
    if tuple(map(int,manager['versionName'].split('.'))) >= (26,16):
        check(room.get('stockControlTitle') is True and room.get('openedPause') is True,
              'Missing visible stock control or interactive room proof')
        returns=room.get('titleFocusReturns')
        check(isinstance(returns,list) and len(returns)<=1 and all(
            f['stage'] in ('enabled','disabled','stop-1','stop-2','stop-4') and re.fullmatch(r'[1-9][0-9]*',f['pid']) and
            f['stalled']=='306f848b06c07a0ab0d69b8537ea6d3f679152e6d0e22638e4cf7dc8d2eda2ac' and
            re.fullmatch('[0-9a-f]{64}',f['visibleTitle']) and f['visibleTitle']!=f['stalled'] for f in returns),
            'Unknown or unresolved title freeze; no playable room proof')


def check_caption_review(notes, room):
    """Bind the four scored, player-rendered title lines to the four signed plays."""
    if room.get('selector')=='GSS':
        screens=room.get('roomScreens',{});notes=[json.loads(n['message']) for n in notes if n['title']=='Observed GSS room pages']
        check(notes==[screens] and set(screens)=={'cold-saved-rooms',*(f'stop-{i}-selected' for i in range(1,5))} and all(re.fullmatch('[0-9a-f]{64}',s) for s in screens.values()) and len(set(screens.values()))>=4,'Missing bound GSS pages');return screens
    rows=[json.loads(n['message']) for n in notes if n['title']=='Four reviewed caption matches']
    check(len(rows)==1 and isinstance(rows[0],list) and len(rows[0])==4 and
          all(type(v) in (float,int) and .78<=v<=1 for v in rows[0]), 'Missing reviewed room title lines')
    for i,h in enumerate(room['captionSha256'],1):
        got=[json.loads(n['message'])['source'] for n in notes if n['title']==f'Observed stop-{i}-caption']
        check(got==[h],'Caption match is not from the selected signed play')
    return rows[0]

def build_outputs(version):
    # Keep the exact artifact contract for old selections. Newer releases include
    # a matched on/off benchmark on the candidate, independent of the four-room AVD.
    writers={'mod-studio-output':'build'}
    if has_library_art(version):writers['separate-mod-observations']='rooms / separate'
    if tuple(map(int,version.split('.'))) >= (26,17):writers['render-budget-benchmark']='rooms / budget'
    if version in POPULATED_FROM:writers['populated-save-retention']='build'
    return set(writers.values())|{'review'},writers


def check_budget_proof(b, manager, source, run):
    mods=HERE.parents[1]/'mods';states=b['conditions'];signs=b['signs']
    check(b['managerPackage']==manager['package']=='app.buffer.n1989.player' and b['source']==source and b['run']==run and b['player']==manager['sha256'] and b['restored'] is True and
          (b['pack'],b['stats'])==tuple(sha((mods/(n+'.roto')).read_bytes()) for n in ('GrannyOptimized','Performance-Stats')),
          'Benchmark does not match the selected player and packs')
    check(set(states)=={'A1','B1','B2','A2'} and set(signs)=={'A1','B1','A2'} and
          all(len(s['signer'])==1 and s['signer']==signs['A1']['signer'] for s in signs.values()) and
          len({s['apk'] for s in signs.values()})>=2 and all((w['limit'],w['limitText'])==('finite 144','FPS Limit (144)') and .58<=w['captionIoU']<=1 for w in states.values()) and
          all(w['seconds']>=10 and w['intervals']>=8 and 0<w['medianMs']<=w['p95Ms']<=w['longestMs'] and
              abs(w['fps']-w['intervals']/w['seconds'])<.1 and len(w['displayed'])>=2 and len(w['pauseObservedMs'])==3 and min(w['pauseObservedMs'])>0 for w in states.values()),
          'Incomplete matched Android benchmark')

    if tuple(map(int,manager['versionName'].split('.'))) >= (26,18):
        # Keep the full Continue button AND the heading independently readable
        # at both render scales. Earlier issued players didn't record these scores.
        for take,w in states.items():
            scores=w.get('optionsIoU')
            check(isinstance(scores,dict) and set(scores)=={'continueButton','heading'} and
                  all(type(x) in (float,int) and .76<x<=1 for x in scores.values()),
                  'Missing stock Options lettering in '+take)

    if tuple(map(int,manager['versionName'].split('.'))) >= (26,19):
        check(all(w.get('grannyEnabled') is False for w in states.values()),
              'Missing matched stock opponent setting')

    if tuple(map(int,manager['versionName'].split('.'))) >= (26,22):
        starts=b.get('launches',{})
        check(isinstance(starts,dict) and starts.keys()==states.keys() and all(isinstance(s,dict) and
              s.get('fromScreen')==('prior-hud' if k=='B2' else 'installer-options') and
              all(type(s.get(p)) is int and s[p]>0 for p in ('fromPid','coldPid')) and s['coldPid']!=s['fromPid']
              for k,s in starts.items()) and starts['B2']['fromPid']==starts['B1']['coldPid'],
              'Missing interactive installer handoff or distinct cold benchmark process')
        outputs=set()
        for take,state in states.items():
            receipt=state.get('firstPlayOutput');keys=('first','asked','afterReply')
            check(isinstance(receipt,dict) and all(type(receipt.get(k)) is int for k in keys),
                  'Missing first Play producer receipt in '+take)
            stamps=tuple(receipt[k] for k in keys)
            check(0<stamps[0]<stamps[1]<stamps[2] and stamps not in outputs,
                  'Repeated or non-advancing first Play producer receipt in '+take)
            outputs.add(stamps)

def check_player_proof(record):
    builds=record['builds'];fresh=record['signedGameHUD'];restart=record['restartGameHUD']
    phases={'GameManager/Days':20.,'UI_Elements/DaysUITexts/Day1Text':20.,'UI_Elements/MainUIElements':1.}
    check(len(builds)==3 and all(b.get('autoOpened') is True for b in builds) and
          [b['timeScale'] for b in builds]==[1,1,1] and [b['introClocks'] for b in builds]==[phases,{},{}] and
          [b['icons'] for b in builds]==['mod','red','stock'] and
          all(abs(b['gravityY'] - expected)<0.0001 for b,expected in zip(builds,[-9.81,-4.905,-9.81])) and
          [b['apk']['label'] for b in builds]==['Fast Intro','NightRun','Granny: Legacy'],
          'Expected the loaded scene clock, HUD restore and unchanged global startup clock')
    # A future edition must not fall back to a clock-only rehearsal when shipping the meter.
    fov=record['savedFov'];chosen=fov['chosen'];updated=fov['afterUpdate']
    def varying(samples):
        return len({tuple(v) for v in samples})>=2 and all(f>0 and ms>0 and abs(f*ms-1000)<(ms*.51+f*.051+1) for f,ms in samples)
    check([b['frameMeter'] for b in builds]==[True,False,False] and builds[0]['apk']['launcher']=='app.buffer.n1989.game.StatsActivity' and
          all(b['apk']['launcher']=='app.buffer.n1989.game.StatsActivity' for b in builds[1:]) and
          varying(record['statsSamples']) and varying(record['menuStatsSamples']) and
          len({b['apk']['package'] for b in builds})==1 and len({tuple(b['apk']['signerSha256']) for b in builds})==1 and
          all(name in record['sha256'] for name in ('Performance-Stats.roto','performance-stats.png','performance-menu.png','stats-gameplay-hud.png',chosen['screen'],updated['screen'])) and
          abs(chosen['fpsLimitKnob']-1004)<=2 and abs(updated['fpsLimitKnob']-1004)<=2 and
          chosen['after']-chosen['before']>=75 and abs(chosen['after']-updated['after'])<=2, 'Missing real frame samples or persisted FOV on game update')
    art=has_library_art(record['manager']['versionName'])
    expected=['Performance Stats, By bufferclick, In use','Fast Intro mod, By bufferclick, Off','Legacy: Granny, By Buffer, In use'] if art else ['Performance Stats, In use','Fast Intro mod, Off','Legacy: Granny, In use']
    colour=record['saturation'];order=record['update']['modOrderAfterUpdate'];menu=record['goldMenu']
    check(colour['pixels']>250 and colour['vsDouble']<8 and colour['vsDouble']+12<colour['vsUnchanged'] and
          menu['from']!=menu['to'] and menu['amount']==1000 and record['shopBalances']==[0,1000,995,995] and record['purchase']=={'item':'Grandpa Option','cost':5,'restoredBalance':995} and
          order==expected and
          len(set(record['update']['updatedBundles']))==2 and all(f==int(f) for f,_ in record['statsSamples']+record['menuStatsSamples']) and
          (record.get('shopProbeSha256')=='1103d0b308abc75d432b2ccd3d200e8c8cc174851ae5b7ac7c1f6bb665a64360' or '0decdf2d830583ffccc9f16ea926b28d1e335bf09ded6cb80b0c2a1ef68b932b' in record['sha256'].values()) and
          all(name in record['sha256'] for name in ['Double-Saturation.roto','shop-off.png','shop-saturated.png','shop-awarded.png','shop-restored.png','shop-purchased.png','layout-moved.png','layout-restored.png','shop-global-again.png','shop-isolated.png']),
          'Missing observed gold, rendered colour, whole FPS or in-place library verification')
    if record['manager']['versionName']=='26.14' or art:
        update=record['update']
        hashes=record['sha256']
        if edition_code(record['manager']['versionName'])>=26020:
            pack_inputs='No-Start-Credits.roto' not in hashes and all(hashes.get(n)==sha((HERE.parents[1]/'mods'/n).read_bytes()) for n in ('Custom-Music.roto','Unlock-All.roto'))
            if edition_code(record['manager']['versionName'])>=26023:pack_inputs=pack_inputs and all(hashes.get(n)==sha((HERE.parents[1]/'mods'/n).read_bytes()) for n in ('Better-Controls.roto','Dynamic-Joystick.roto','No-Annoying-Controls.roto'))
        else:pack_inputs='No-Start-Credits.roto' in hashes
        check(update.get('from')=='26.13' and update.get('to')==record['manager']['versionName'] and update.get('statsFrom')=='1.1' and
              update.get('markedBeforeUpdate')==[label+', '+mod_update_badge(record['manager']['versionName']) for label in order[:2]] and
              update['updatedBundles'][-1]=='16978da8-36a3-4a52-a854-3304743086b3' and
              'mod-update-badges.png' in record['sha256'] and pack_inputs,
              'Missing the 26.13 library, distinct update notices or retained meter family')
    if tuple(map(int, record['manager']['versionName'].split('.'))) >= (26,16):
        check('available-before-download.png' in record['sha256'] and
              all(record['update'].get(k) is True for k in ('announcedBeforeApk','installDisabledUntilVerified','knownOfferOnColdEntry','optOutAndManual')),
              'Missing discovery-before-download, verified install, cached launch or opt-out check')
    from math import dist
    retained=tuple(map(int,record['manager']['versionName'].split('.'))) >= (26,18)
    layout=record['controlPosition']
    if tuple(map(int,record['manager']['versionName'].split('.'))) >= (26,19):
        check(re.fullmatch('[a-f0-9]{64}',record['sha256'].get('published-mod-details.png','')), 'Missing Published mods page in the signed shipping-package player')
    if retained:
        check(record['update'].get('modOfferCounts')==['1 mod can be updated','2 mods can be updated'],
              'Missing singular and plural mod update offers')
        check(all(abs(layout['sensitivityChosen']-layout[k])<=2 for k in ('sensitivityCold','sensitivityAfterSign')) and 'mods-updated.png' in record['sha256'],'Missing retained sensitivity or mod update receipt')
    check(layout['control']=='movement stick' and dist(layout['stockAt'],layout['movedAt'])>120 and
        dist(layout['movedAt'],layout['sameSignCold'])<=6 and dist(layout['movedAt' if retained else 'stockAt'],layout['afterSign'])<=6 and
        all(n in record['sha256'] for n in ('layout-original.png','layout-saved.png')) and
        re.fullmatch(r'app[.]buffer[.]n1989[.]mods[.]local[.]p[0-9a-f]{24}',record['isolatedPackage']) and
        record['isolatedPackage']!=builds[0]['apk']['package'],
        'Missing edition-specific layout behavior or isolated profile')
    for hud in (fresh,restart):
        stamps={name:[t for t,phase in hud['signals'] if phase==name] for name in ('loaded','day','control')}
        check(len(stamps['control'])==1 and bool(stamps['day']), 'No single causal control handoff')
        entry=min(stamps['loaded'] or stamps['day']);control,=stamps['control']
        check(entry<=min(stamps['day'])<=max(stamps['day'])<=control and
              abs((control-entry)-hud['secondsEntryToControl'])<=.001, 'Phase timestamps and duration disagree')
        check(hud['foreground']==builds[0]['apk']['package'] and 0<hud['hud']<hud['frames'] and
              hud['afterGear'] in record['sha256'] and hud['recording'] in record['sha256'] and
              hud['gearResponded'] and 0<hud['secondsEntryToControl']<17 and
              {'day','control'}<={phase for _,phase in hud['signals']}<= {'loaded','day','control'},
              'No verified fast handoff and working pause control in the actual player-built game')
    check(record['resumeKeptClock'] is True and re.fullmatch(r'[1-9][0-9]*',fresh['pid']) and fresh['pid']==restart['pid'] and
          fresh['recording']!=restart['recording'] and fresh['afterGear']!=restart['afterGear'],
          'Expected two different recordings in the same game process')

def main():
    check((os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_REF'], os.environ['RUNNER_ENVIRONMENT']) ==
          (REPO, 'refs/heads/' + BRANCH, 'github-hosted'), 'Unexpected release context')
    receipt = json.loads((HERE / 'edition.json').read_text())
    run, src, artifact, digest = (receipt[k] for k in ('run', 'source', 'artifact', 'apkSha256'))
    version = (HERE.parent/'version.txt').read_text().strip();check(re.fullmatch(r'[0-9]{2}[.][1-9][0-9]{0,2}',version), 'Invalid version')
    check(receipt['channel'] == 'stable', 'Only stable player releases can be published')
    tag = '1989-player-v' + version
    url = f'https://github.com/{REPO}/releases/download/{tag}/{NAME}'
    package = 'app.buffer.n1989.player'
    check(receipt['tag'] == tag and type(run) is int and type(artifact) is int and
          re.fullmatch('[0-9a-f]{40}', src) and re.fullmatch('[0-9a-f]{64}', digest), 'Invalid release receipt')
    # The tag identifies the commit containing this reviewed receipt. The binary still comes
    # exclusively from the pinned ancestor's tested artifact, never a rebuild of the tag.
    target=os.environ['GITHUB_SHA']
    check(receipt['tagTarget']=='reviewed-branch-head' and re.fullmatch('[0-9a-f]{40}',target), 'Invalid handoff target')
    subprocess.run(['git','merge-base','--is-ancestor',src,target],check=True)
    route = f'actions/runs/{run}'
    r = api(route)
    check((r['conclusion'], r['head_sha'], r['head_branch'], r['head_repository']['full_name'], r['path']) ==
          ('success', src, BRANCH, REPO, '.github/workflows/1989-mod-studio.yml'), 'Wrong Android build')
    if tuple(map(int,version.split('.'))) >= (26,18):
        from feature_evidence import check_runs
        features=check_runs(api,REPO,BRANCH,src,version)
        selected=HERE.parents[1]/'checks/results/mod-studio'/('v'+version)/'new-features.json'
        check(json.loads(selected.read_bytes())==features,'The selected feature recordings differ from the passing jobs')
    from run_evidence import outputs
    rooms = has_library_art(version)
    expected_jobs,writers=build_outputs(version)
    jobs, artifacts = outputs(api,route,r,expected_jobs,writers)
    art = artifacts['mod-studio-output']
    check(art['id'] == artifact and art['name'] == 'mod-studio-output' and not art['expired'] and
          art['size_in_bytes'] <= 64 * 1024**2, 'Not the reviewed artifact')
    with tempfile.TemporaryDirectory(dir=os.environ['RUNNER_TEMP']) as temp:
        d = Path(temp)
        archive = d / 'checked.zip'
        with archive.open('xb') as out:
            subprocess.run(['gh', 'api', f'repos/{REPO}/actions/artifacts/{artifact}/zip'], stdout=out, check=True)
        check('sha256:' + sha(archive.read_bytes()) == art['digest'], 'Artifact digest mismatch')
        with zipfile.ZipFile(archive) as z:
            check(len(z.namelist()) == len(set(z.namelist())) and 0 < z.getinfo(NAME).file_size < 16 * 1024**2
                  and z.getinfo('record.json').file_size < 512 * 1024, 'Invalid members')
            data = z.read(NAME)
            device_bytes = z.read('record.json'); record = json.loads(device_bytes)
        manager = record['manager']
        check((record['source'],record['run'],record['api'],record['noPublicGameApk'],record['stockStillExact']) ==
              (src,run,34,True,True) and record['update']['userConfirmed'] and record['update']['libraryPreserved'] and len(record['builds'])>=3, 'Player/device record mismatch')
        check((manager['package'],manager['label'],manager['versionName'],manager['bytes'],manager['sha256'],record['sha256'][NAME],sha(data)) ==
              (package,'1989',version,len(data),digest,digest,digest), 'Not the tested player APK')
        from upgrade_pair import edition_code
        check(manager['versionCode']==edition_code(version),'Manager version code does not match the edition')
        check_player_proof(record)
        results=HERE.parents[1]/'checks/results/mod-studio'
        if version in POPULATED_FROM:
            from retention_evidence import retention
            prior=POPULATED_FROM[version]
            old=json.loads((results/f'v{prior}/record.json').read_bytes())['manager']
            proof=retention(api,jobs['build']['id'],artifacts['populated-save-retention'],src,run,old,manager)
            check(json.loads((results/f'v{version}/provenance.json').read_bytes())['populatedSave']==proof,'Populated device readback changed')
        if tuple(map(int,version.split('.')))>=(26,22):
            from older_evidence import evidence
            check(manager['minSdk']=='26' and json.loads((results/f'v{version}/provenance.json').read_bytes())['olderSigning']==evidence(api,REPO,BRANCH,src,version),'Older Android signing evidence changed')
        check_standalone_player(data, requires_visual=edition_code(version)>=26018,edition=version)
        if rooms:
            job=jobs['rooms / separate']
            notes=api(f"check-runs/{job['id']}/annotations?per_page=100")
            room,=[json.loads(n['message']) for n in notes if n['title']=='Standalone room mod']
            check_room_proof(room,manager,src,run,(HERE.parents[1]/'mods/Granny-Spawn-Selector.roto').read_bytes())
        if 'rooms / budget' in jobs:
            check_caption_review(notes,room)
            rows=api(f"check-runs/{jobs['rooms / budget']['id']}/annotations?per_page=100")
            budget,=[json.loads(n['message']) for n in rows if n['title']=='GrannyOptimized benchmark']
            check_budget_proof(budget,manager,src,run)
        file=d/NAME;file.write_bytes(data);assets=[str(file)]
        fp,=manager['signerSha256'];check(re.fullmatch(r'[0-9a-f]{64}',fp),'No verified signer')
        expected=(HERE/'previous-stable.txt').read_text().strip() if (HERE/'previous-stable.txt').is_file() else None
        check_stable_predecessor(version,fp,d,expected)
        feed=dict(schema=1,channel='stable',package=package,version=version,versionCode=manager['versionCode'],bytes=len(data),apk='downloads/'+NAME,sha256=digest,signerSha256=fp)
        latest=d/'latest.json';latest.write_text(json.dumps(feed,indent=2)+'\n');assets.append(str(latest))
        if tuple(map(int,version.split('.'))) >= (26,16):
            # Public device evidence for the next automatic handoff. Never distribute a game or a test archive.
            proof=d/'tested-player.json';proof.write_bytes(device_bytes);assets.append(str(proof))
        edition_notes = '''- Import **Granny Spawn Selector** separately. In Play → Options the new four-stop slider is independent of Item Preset. Disable it and sign again to restore stock. The player contains no mod packs.
- The library shows each mod’s icon and author, including disabled and skipped entries. **View on GitHub** opens the [player repository](https://github.com/bufferclick/1989).
- Performance Stats moves **two physical pixels right**; its height, opacity and bottom inset have not changed.
''' if version=='26.15' else ''
        if version=='26.16':
            edition_notes = '- **New update available** appears on entry as soon as a newer stable release is known. The APK downloads automatically. **Update** becomes available only after verification; Android still asks before installing. **Later** and the auto-check setting are respected.\n'
        if version=='26.17':
            edition_notes='- The Granny spawn slider sits lower and names the selected room. Performance Stats is two pixels higher. No Start Credits removes the two game credits. The Unity wordmark remained visible in the recorded cold launch even with a 0.04 s playlist entry; this is not a 50× loading speedup. GrannyOptimized is a separate optional mobile render profile; no mod is preinstalled.\n'
        credits_note='removes the two game credit slides; the Unity splash stays'
        if tuple(map(int,version.split('.'))) >= (26,18):
            credits_note='was tested with revision **1.1**: the signed game covered startup with a dismissible local loading screen. This does not disable Unity, speed the engine up 50× or replace the previous 1.0 download'
            edition_notes='- The library keeps a **mods updated** receipt with old → new versions. Global settings retain stock button positions and sensitivity. Better Controls profiles support dragging, scale, opacity and apply-to-all on the next sign.\n- Performance Stats adds battery °C and the reported OS thermal status. Neither is a CPU sensor or proof of cooling. Unbuffered touchscreen dispatch is requested for all signed games, not a maximum-latency guarantee.\n'
            edition_notes+='- A compatible library update shows **1 mod can be updated** or **X mods can be updated**. Look for **update available** under each eligible mod, including mods that are off. Tap the count to replace those versions; this alone does not update your installed game. '
            edition_notes+=('Use **Add mod → Published mods** to browse, see details, and install directly in your private library. Previous imports stay in place when a listing is withdrawn.\n' if tuple(map(int,version.split('.'))) > (26,18) else 'Use **Add mod → Download published mods** for first installs, then choose the individual `.roto` files in Android Files.\n')
            skin_run=features['skin-device']['run']
            edition_notes+=f'- **TEXTURES support:** a compatible pack can open Android Files from the title and select a rigged GLB for the living Granny visual. Sign again and confirm the game update after choosing or restoring. This is not hot reload and does not replace the material or hitbox. [Installed visual and restoration check](https://github.com/{REPO}/actions/runs/{skin_run}). The player download contains neither the pack nor a model.\n'
        startup_line=f'The optional, separately downloaded **No Start Credits** mod {credits_note}.'
        stats_line='If you use the separately downloaded **Performance Stats**, its display is 10sp at **50% opacity**, bottom left.'
        if edition_code(version)>=26020:
            startup_line='**Quiet startup is built in**, including with no mods enabled. No Start Credits is retired. The upward-facing cat and “wait a sec.” cover the normal Unity startup, not an instant-load promise.'
            stats_line='In **Mod Menu → Performance Stats** choose the corner, colour and fields, including the last battery reading and Android thermal status.'
            edition_notes="""- After updating the player, leave Global settings on, tap **Sign Granny**, then approve Android’s **Update** for the game. Do not uninstall either app. Even an empty library now builds the title **Mod Menu** between Play and Quit and **Options → Visuals → More settings** (V-Sync, 30–144 FPS presets, FOV and rendering API on supported hardware).
- With **Better Controls**, Pause → Controls Positioning opens the six actual game controls; drag and resume without rebuilding. With **TEXTURES**, the button left of Shop opens a centered chooser. Large compatible rigged GLBs are optimized on import; sign again after choosing or restoring. Published mods puts Back and Refresh below the list.
- **Custom Music** and **Unlock All** are separate 1.0 mods for this player. Use Add mod → Published mods after the compatible pack batch is issued, or import the individual .roto files. Choose title, regular or chase WAVs (including the spider option) in Mod Menu and sign once more. Unlock missing local colours and coin purchases in Mod Menu → Unlock All; no currency or online purchases are granted.
"""
        if version=='26.21':
            startup_line='The local loading screen reads **`wait a sec :3`**. It does not shorten engine initialization.'
            edition_notes="""- **Keep the game and 1989 installed.** Updating the player does not touch the game. Use **⋯ → Installed game copies** to check the selected package. Global settings targets a copy; it is not a backup or a way to combine saves. If progress looks missing, keep all copies. You can export supported settings to a **new** file without opening Unity. Don't import over a save to test it.
- To apply this game-host update, sign for the **same** game and accept Android’s **Update**. Stop if it says **Install** when you expected Update. The new host discards the unsupported Vulkan selection before Unity starts. **Visuals → More settings** has the game’s FPS slider and shows the chosen API. Auto or OpenGL ES 3 applies on next launch; FOV stays on Visuals. No re-sign for these controls.
- **Mod Menu** stays in the game window. **Better Controls** uses the game’s own HUD art; move controls live under Pause → Controls Positioning. Changes to build-preset size/opacity, mods, music or mesh still need one confirmed game update.
- **TEXTURES** accepts the reported multi-part Christmas Grandpa GLB, fitted to the living actor’s game rig. **Custom Music** uses Files and Android’s decoders, not a WAV-only extension filter. Unsupported or cancelled selections keep the previous track. No pack, song, character model or game art is bundled.
"""
        if version=='26.22':
            startup_line='`wait a sec :3` has a white loading strip. This is a readiness indicator, not a speed or FPS claim.'
            stats_line='In **Mod Menu**, select **Performance Stats → Settings** to edit its readings and position.'
            edition_notes="""- Keep both apps installed. After updating 1989, sign your **existing** global game once to add the new runtime. Confirm **Update**, not a fresh Install. Later, **Play installed game** opens an unchanged copy directly.
- Older devices: this player supports Android 8.0 and later. Signing checks storage as it builds and verifies the game before asking Android to install. The game still requires a compatible ARM runtime.
- The white **Mod Menu** puts the installed library on the left. Select a row to read its author, version and any overridden settings. **Settings** opens that mod; **Back** returns to the same row. **Application status** separates live settings, next-launch requests and pending changes for one game update.
- **Custom Music → Settings → Tracks and spider chase** shows each file, duration and what the installed game uses. Audition **Selected** or **Original**. Cancel or an unreadable replacement keeps the previous file. Updating the song you hear in gameplay still requires updating the game package.
- With **Better Controls enabled in the updated game**, open **Pause → Controls Positioning**. Drag a face, resize it (50–200%) or change its opacity (0–100%). **Apply to all** copies both appearance settings to all six controls, not their positions. **Test in game** tries the draft; **Save** keeps it in this game without shaking the phone or signing again. Turning the mod off and updating the game restores the stock editor.
- Mobile 1.3.3’s inspected title and house shaders have GLES targets only. Auto and OpenGL ES 3 remain available. **Vulkan is not included**; no Vulkan FPS comparison is claimed.
"""
        if version=='26.23':
            edition_notes = '- Open your existing player to get the automatic update, or choose **⋯ → Updates → Check now**. 26.22 displays **New update available**; the updated player uses **new upd available** for the next newer release. **Later** and automatic-check preferences still apply.\n'
            edition_notes += '- Mod replacements now show the old and new versions before changing your library. Cancel keeps the installed copies.\n'
            edition_notes += '- Separate mods: **No Annoying Controls** keeps a button drag out of camera look; **Dynamic Joystick** adds a selectable movement zone (bottom-left quarter by default) without removing the normal stick. **Better Controls** uses a full-screen editor with tap-to-edit appearance and confirmed Reset.\n'
            edition_notes += '- To apply the text-only startup to your game, sign the same copy and accept Android’s **Update**. Do not uninstall or clear either app.\n'
        if edition_code(version)>=26022 and features['boot-check']['observation'].get('loadingPresentation')=='caption-only':
            startup_line='The centered **`wait a sec :3`** caption has no loading bar. Tap it to show the game.'
        minimum='Android 8.0+ (API 26)' if manager.get('minSdk')=='26' else 'Android 9+'
        notes=d/'notes.md'
        notes.write_text(f'''[**Download 1989.apk**]({url}) · {minimum}. **Player only: no game and no mods are included.** A new installation starts with an empty mod library. An in-place update keeps the library you already have.

To use a mod, download its `.roto` separately from the [mods site](https://1989.ro.to/mods/), then choose **Add mod → Choose .roto files → Sign Granny**. Android prompts you to install the verified game copy directly. There is no public APK to find in Downloads. If prompted, allow installation from 1989; you still approve the install yourself.

**What changed in {version}**

{edition_notes}- Each eligible mod shows **{mod_update_badge(version)}**. Tap **1 mod can be updated** (or the plural count) to {"review and confirm the replacements" if edition_code(version)>=26023 else "replace those versions in place"}, then **Sign Granny** and confirm Android's game **Update**. The player update alone does not rebuild an already installed game.
- {stats_line} It displays FPS and milliseconds per delivered game frame, not network latency. Keep your existing pack family and library order.
- {startup_line} **More options → Global settings file** exports/imports the supported local preferences as readable `global.settings`. It is not a complete save backup.
- Leave **Global settings** on to keep using the same signed game. Do not uninstall the game or 1989 to update.

[Community mods](https://1989.ro.to/mods/) · [Compiler, mods and guide releases](https://github.com/{REPO}/releases). Mods are separate downloads. Tap a library entry to move it up/down. On Home, **Advanced settings → Edit** changes the game name and icon. Under **⋯**: Appearance, Updates, game file and links.

Keep any earlier 1989 app and its data; different installations have different game signing keys. This is the retained-key stable update channel.

[Android 14 checks, including a same-key self-update rehearsal](https://github.com/{REPO}/actions/runs/{run}). Tested [APK source](https://github.com/{REPO}/commit/{src}) · manager SHA-256 `{digest}`. The release uses those exact tested bytes; the versioned update record identifies this APK.
''')
        # New-release-only: `gh release create` refuses an existing release. Never clobber or retag.
        refs = api('git/matching-refs/tags/' + tag)
        check(not any(ref['ref'] == 'refs/tags/' + tag for ref in refs), 'Release tag already exists; not modifying it')
        # Keep the tested binary pinned to its artifact but issue the *tag* only
        # at the current reviewed handoff. Never ask for a token that can tag a
        # superseded workflow commit or silently retarget to an unreviewed tip.
        check(api('git/ref/heads/'+BRANCH)['object']['sha']==target,
              'Publishing commit is no longer the branch head; no release created')
        require_public_repository()
        gh('release', 'create', tag, *assets, '--repo', REPO, '--target', target, '--latest=false',
           '--title', f'1989 {version} for Android · Stable update', '--notes-file', str(notes))
        hosted = api('releases/tags/' + tag)
        check({a['name'] for a in hosted['assets']} == {Path(path).name for path in assets}, 'Unexpected release members')
        check(not hosted['draft'] and hosted['prerelease'] is False and api('git/ref/tags/' + tag)['object']['sha'] == target, 'Unexpected published release')
        # Stable phones read latest.json before deciding whether to fetch an APK. Verify both
        # public paths anonymously, not just that a release asset with that name exists.
        for path in map(Path, assets):
            public_url = url.rsplit('/', 1)[0] + '/' + path.name
            expected = path.read_bytes()
            asset, = [a for a in hosted['assets'] if a['name'] == path.name]
            check((asset['state'], asset['size'], asset['digest'], asset['browser_download_url']) ==
                  ('uploaded', len(expected), 'sha256:' + sha(expected), public_url), 'Published asset metadata differs')
            public = d / ('from-release-' + path.name)
            subprocess.run(['curl', '--fail', '--silent', '--show-error', '--location', '--proto', '=https', '--proto-redir', '=https',
                            '--max-filesize', str(len(expected)), '--max-time', '100', '--retry', '3', '--output', public, public_url], check=True)
            check(public.read_bytes() == expected, 'Public download did not match reviewed bytes: ' + path.name)
            if path.name == 'latest.json':
                print(f'::notice title=Verified stable update record::{public_url} {sha(expected)}', flush=True)
        print(f'::notice title=Verified public APK::{url} {len(data)} {digest}', flush=True)


if __name__ == '__main__':
    main()
