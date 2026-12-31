"""Offline release fixtures; does not write to GitHub, sign, or create an APK."""
import contextlib,io,importlib.util,json,os,subprocess,tempfile,zipfile
from pathlib import Path
from unittest.mock import patch
sp=importlib.util.spec_from_file_location('release',Path(__file__).with_name('release.py'));pub=importlib.util.module_from_spec(sp);sp.loader.exec_module(pub)
# A minimal ZIP fixture, not a signed APK. The actual signature and package identity
# come from the recorded Android build and the handoff job.
def player_fixture(*extra):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as app:
        app.writestr('AndroidManifest.xml',b'offline non-Android fixture')
        for n in extra:app.writestr(n,b'not a real mod')
    return b.getvalue()
for name in ('assets/a.roto','assets/a.ROTO','assets/example.1989project','assets/game.apk','assets/private.p12'):
    try:pub.check_standalone_player(player_fixture(name))
    except ValueError:pass
    else:raise AssertionError('Bundled content in the player: '+name)

for marker in (b'RotoTestOptions', b'RotoTestWait', b'RotoTestPanel', b'RotoStartup'):
    b=io.BytesIO(player_fixture())
    with zipfile.ZipFile(b,'a') as app:app.writestr('assets/frame-meter.bin',b'diagnostic tag: '+marker)
    try:pub.check_standalone_player(b.getvalue())
    except ValueError:assert marker!=b'RotoStartup'
    else:assert marker==b'RotoStartup'

for member in ('classes.dex','classes2.dex','classes10.dex'):
    b=io.BytesIO(player_fixture())
    with zipfile.ZipFile(b,'a') as app:app.writestr(member,b'Lapp/buffer/n1989/fixture/SigningHeapProbe;')
    try:pub.check_standalone_player(b.getvalue())
    except ValueError:pass
    else:raise AssertionError('Heap-pressure fixture in the shipping player: '+member)

for observer in (True,False,None):
    b=io.BytesIO(player_fixture())
    if observer is not None:
        with zipfile.ZipFile(b,'a') as z:z.writestr('assets/textures.json',json.dumps(dict(schema=1,observer=observer)))
    try:pub.check_standalone_player(b.getvalue(),requires_visual=True)
    except ValueError:assert observer is not False
    else:assert observer is False

with tempfile.TemporaryDirectory() as temp:
    root=Path(temp);here=root/'publish';here.mkdir();(root/'version.txt').write_text('26.13\n');src='a'*40;blob=player_fixture();sha=pub.sha(blob);fp='f'*64
    env={'GITHUB_REPOSITORY':pub.REPO,'GITHUB_REF':'refs/heads/'+pub.BRANCH,'RUNNER_ENVIRONMENT':'github-hosted','GITHUB_SHA':'b'*40,'RUNNER_TEMP':temp}
    pkg='app.buffer.n1989.player';tag='1989-player-v26.13';url=f'https://github.com/{pub.REPO}/releases/download/{tag}/1989.apk'
    rec=dict(tag=tag,tagTarget='reviewed-branch-head',channel='stable',run=12,source=src,artifact=19,apkSha256=sha)
    receipt=here/'edition.json'
    for wrong in [dict(channel='preview',tag='1989-player-preview-v26.13'),dict(channel='preview'),dict(channel='device-test')]:
        receipt.write_text(json.dumps(rec|wrong))
        with patch.dict(os.environ,env),patch.object(pub,'HERE',here),patch.object(pub,'gh') as network:
            try:pub.main()
            except ValueError as e:assert 'Only stable' in str(e)
            else:raise AssertionError('A non-stable receipt reached the publisher')
            network.assert_not_called()
    receipt.write_text(json.dumps(rec))
    manager=dict(package=pkg,label='1989',versionName='26.13',versionCode=26013,bytes=len(blob),sha256=sha,signerSha256=[fp]);r=dict(source=src,run=12,api=34,stockStillExact=True,noPublicGameApk=True,manager=manager,update=dict(userConfirmed=True,libraryPreserved=True),builds=[dict(autoOpened=True,timeScale=t,gravityY=y,icons=i,apk=dict(label=label,package='game',signerSha256=[fp])) for t,y,i,label in [(1,-9.81,'mod','Fast Intro'),(1,-4.905,'red','NightRun'),(1,-9.81,'stock','Granny: Legacy')]],signedGameHUD=dict(foreground='game',introFrame=1,hud=3,frames=10,afterGear='pause',recording='movie'),sha256={pub.NAME:sha,'movie':sha,'pause':sha});archive=root/'fixture.zip'
    phases={'GameManager/Days':20.,'UI_Elements/DaysUITexts/Day1Text':20.,'UI_Elements/MainUIElements':1.}
    for i,b in enumerate(r['builds']):b['introClocks']=phases if i==0 else {}
    for i,b in enumerate(r['builds']):b.update(frameMeter=(i==0));b['apk']['launcher']='app.buffer.n1989.game.StatsActivity'
    r.update(statsSamples=[[20.,50.],[30.,33.3]],menuStatsSamples=[[10.,100.],[25.,40.]],savedFov={'chosen':dict(before=640,after=760,screen='fov.png',fpsLimitKnob=1004),'afterUpdate':dict(after=760,screen='saved.png',fpsLimitKnob=1004)})
    r['sha256'].update({n:sha for n in ('Performance-Stats.roto','performance-stats.png','performance-menu.png','stats-gameplay-hud.png','fov.png','saved.png')})
    # Synthetic shape for the current publisher. Nothing here is a device receipt.
    r.update(saturation=dict(pixels=2000,vsDouble=1,vsUnchanged=25),
             goldMenu={'from':[1050,300],'to':[880,320],'amount':1000},shopBalances=[0,1000,995,995],
             purchase=dict(item='Grandpa Option',cost=5,restoredBalance=995),
             isolatedPackage='app.buffer.n1989.mods.local.p'+'1'*24,
             controlPosition=dict(control='movement stick',stockAt=[210,522],movedAt=[414,462],
                                  sameSignCold=[414,462],afterSign=[210,522]))
    r['update'].update(modOrderAfterUpdate=['Performance Stats, In use','Fast Intro mod, Off','Legacy: Granny, In use'],
                       updatedBundles=['5eb9fc42-0407-4de4-9599-000000000001','5eb9fc42-0407-4de4-9599-000000000002'])
    r['shopProbeSha256']='1103d0b308abc75d432b2ccd3d200e8c8cc174851ae5b7ac7c1f6bb665a64360'
    for name in ('Double-Saturation.roto','shop-off.png','shop-saturated.png','shop-awarded.png',
                 'shop-restored.png','shop-purchased.png','layout-original.png','layout-moved.png','layout-saved.png',
                 'layout-restored.png','shop-global-again.png','shop-isolated.png'):
        r['sha256'][name]=sha
    r['signedGameHUD'].update(gearResponded=True,pid='124',secondsEntryToControl=3.,signals=[(1.,'loaded'),(1.4,'day'),(4.,'control')])
    r['resumeKeptClock']=True;r['restartGameHUD']=dict(r['signedGameHUD'],recording='again',afterGear='restartPause');r['sha256'].update(again=sha,restartPause=sha)
    for state in ('failed','corrupt','spent','superseded','private','internal','numbered-package','fixture-package','invalid-readback','valid'):
        # Even a receipt labeled stable cannot promote a previously issued
        # side-by-side APK or a non-shipping rehearsal package.
        identity={'numbered-package':pkg+'.preview2613','fixture-package':pkg+'.rehearsal'}.get(state,pkg)
        with zipfile.ZipFile(archive,'w') as z:
            z.writestr(pub.NAME,blob);z.writestr('record.json',json.dumps(r|{'manager':manager|{'package':identity}}))
        calls=[];assets=[];public_files={}
        def api(path):
            return {'git/ref/heads/'+pub.BRANCH:{'object':{'sha':'c'*40 if state=='superseded' else env['GITHUB_SHA']}},'git/matching-refs/tags/1989-player-v':[], 'actions/runs/12':dict(conclusion='failure' if state=='failed' else 'success',head_sha=src,head_branch=pub.BRANCH,head_repository={'full_name':pub.REPO},path='.github/workflows/1989-mod-studio.yml'),'actions/runs/12/jobs':{'jobs':[dict(name=n,conclusion='success') for n in ('build','review')]},'actions/runs/12/artifacts':{'artifacts':[dict(id=19,name='mod-studio-output',expired=False,size_in_bytes=archive.stat().st_size,digest='sha256:'+('0'*64 if state=='corrupt' else pub.sha(archive.read_bytes())))]},'git/matching-refs/tags/'+tag:[dict(ref='refs/tags/'+tag)] if state=='spent' else [],'releases/tags/'+tag:dict(draft=False,prerelease=False,assets=assets),'git/ref/tags/'+tag:{'object':{'sha':env['GITHUB_SHA']}}}[path]
        def cmd(args,**kw):
            if args[:2]==['git','merge-base']:pass
            elif args[:2]==['gh','api']:kw['stdout'].write(archive.read_bytes())
            elif args[0]=='curl':
                b=public_files[args[-1]];bad=state=='invalid-readback' and args[-1].endswith('/latest.json')
                Path(args[-2]).write_bytes(b[:-1] if bad else b)
            else:raise AssertionError(args)
        def gh(*args):
            if args == ('api','repos/'+pub.REPO):
                return json.dumps(dict(full_name=pub.REPO, private=state=='private',
                                       visibility=state if state in ('private','internal') else 'public'))
            assert args[:3]==('release','create',tag) and args[args.index('--target')+1]==env['GITHUB_SHA'] and '--prerelease' not in args and '--latest=false' in args;assert Path(args[3]).read_bytes()==blob
            assert json.loads(Path(args[4]).read_text())['signerSha256']==fp
            for f in map(Path,args[3:args.index('--repo')]):
                u=url.rsplit('/',1)[0]+'/'+f.name;b=f.read_bytes();public_files[u]=b
                assets.append(dict(name=f.name,state='uploaded',size=len(b),digest='sha256:'+pub.sha(b),browser_download_url=u))
            calls.append(args)
        with patch.dict(os.environ,env),patch.object(pub,'HERE',here),patch.object(pub,'api',api),patch.object(pub,'gh',gh),patch.object(subprocess,'run',cmd):
            try:
                with contextlib.redirect_stdout(io.StringIO()):pub.main()
            except ValueError:assert state!='valid' and len(calls)==int(state=='invalid-readback')
            else:assert state=='valid' and len(calls)==1
print('Stable-only publisher rejected a preview before any network call; valid stable bytes and feed verified.')

# A stable successor must retain the verified signer recorded for the previous stable app.
with tempfile.TemporaryDirectory() as td:
    tag='1989-player-v26.8';url=f'https://github.com/{pub.REPO}/releases/download/{tag}/latest.json'
    data=json.dumps(dict(version='26.8',package='app.buffer.n1989.player',channel='stable',signerSha256=fp)).encode()
    def previous(path):
        return {'git/matching-refs/tags/1989-player-v':[{'ref':'refs/tags/'+tag}], 'releases/tags/'+tag:dict(draft=False,prerelease=False,tag_name=tag,assets=[dict(name='latest.json',state='uploaded',size=len(data),digest='sha256:'+pub.sha(data),browser_download_url=url)])}[path]
    def read(args,**kw):assert args[-1]==url;Path(args[-2]).write_bytes(data)
    with patch.object(pub,'api',previous),patch.object(subprocess,'run',read):
        pub.check_stable_predecessor('26.12',fp,Path(td))
        for v,key in [('26.12','0'*64),('26.8',fp)]:
            try:pub.check_stable_predecessor(v,key,Path(td))
            except ValueError:pass
            else:raise AssertionError('Unsafe stable update')
print('A later stable release must have a higher edition and the original signing identity.')

for missing in ('autoOpened','game clock','gravity','restore','restart','control','frozen meter','cap moved','FOV reset','meter left installed','different game','different game signer','no award','no purchase','no retained balance',
                'no saturation reversal','menu not moved','same bundle twice','update changed priority','fractional fps',
                'position only previewed','position not saved','position not reset','no isolated game','missing screen'):
    import copy
    bad=copy.deepcopy(r)
    if missing=='autoOpened':bad['builds'][1]['autoOpened']=False
    elif missing=='game clock':bad['builds'][0]['timeScale']=20
    elif missing=='gravity':bad['builds'][1]['gravityY']=-9.81
    elif missing=='restore':bad['builds'][0]['introClocks']['UI_Elements/MainUIElements']=20.
    elif missing=='restart':bad['restartGameHUD']['pid']='180'
    elif missing=='frozen meter':bad['statsSamples']=[[20.,50.]]*5
    elif missing=='cap moved':bad['savedFov']['chosen']['fpsLimitKnob']+=12
    elif missing=='FOV reset':bad['savedFov']['afterUpdate']['after']=bad['savedFov']['chosen']['before']
    elif missing=='different game':bad['builds'][1]['apk']['package']='other'
    elif missing=='different game signer':bad['builds'][1]['apk']['signerSha256']=['e'*64]
    elif missing=='meter left installed':bad['builds'][1]['frameMeter']=True
    elif missing=='no award':bad['shopBalances'][1]=0
    elif missing=='no purchase':bad['purchase']['cost']=0
    elif missing=='no retained balance':bad['shopBalances'][-1]=0
    elif missing=='no saturation reversal':bad['saturation']['vsDouble']=bad['saturation']['vsUnchanged']
    elif missing=='menu not moved':bad['goldMenu']['to']=bad['goldMenu']['from']
    elif missing=='same bundle twice':bad['update']['updatedBundles'][1]=bad['update']['updatedBundles'][0]
    elif missing=='update changed priority':bad['update']['modOrderAfterUpdate'].reverse()
    elif missing=='fractional fps':bad['statsSamples'][0][0]+=.01
    elif missing=='position only previewed':bad['controlPosition']['movedAt']=bad['controlPosition']['stockAt']
    elif missing=='position not saved':bad['controlPosition']['sameSignCold']=bad['controlPosition']['stockAt']
    elif missing=='position not reset':bad['controlPosition']['afterSign']=bad['controlPosition']['movedAt']
    elif missing=='no isolated game':bad['isolatedPackage']=bad['builds'][0]['apk']['package']
    elif missing=='missing screen':del bad['sha256']['shop-global-again.png']
    else:bad['signedGameHUD']['hud']=0
    try:pub.check_player_proof(bad)
    except ValueError:pass
    else:raise AssertionError('Accepted invalid proof: '+missing)
print('26.13 publisher rejected incomplete Shop, colour, layout, library and isolation fixtures. No live release or device involved.')

# A complete 26.13 record still does not attest to a 26.14 family replacement.
candidate=copy.deepcopy(r)
candidate['manager'].update(versionName='26.14',versionCode=26014)
for step in ('wrong edition','missing badges','missing families','valid'):
    if step=='missing badges':candidate['update'].update({'from':'26.13','to':'26.14','statsFrom':'1.1'})
    if step=='missing families':candidate['update']['markedBeforeUpdate']=[x+', UPDATE AVAILABLE' for x in candidate['update']['modOrderAfterUpdate'][:2]]
    if step=='valid':
        candidate['update']['updatedBundles'][-1]='16978da8-36a3-4a52-a854-3304743086b3'
        candidate['sha256'].update({'No-Start-Credits.roto':sha,'mod-update-badges.png':sha})
    try:pub.check_player_proof(candidate)
    except ValueError:assert step!='valid'
    else:assert step=='valid'
print('The 26.14 gate additionally checks the marked rows, previous edition and published meter family.')

candidate['manager'].update(versionName='26.15',versionCode=26015);candidate['update']['to']='26.15'
try:pub.check_player_proof(candidate)
except ValueError:pass
else:raise AssertionError('Missing row authors accepted')
order=['Performance Stats, By bufferclick, In use','Fast Intro mod, By bufferclick, Off','Legacy: Granny, By Buffer, In use']
candidate['update'].update(modOrderAfterUpdate=order,markedBeforeUpdate=[x+', UPDATE AVAILABLE' for x in order[:2]])
pub.check_player_proof(candidate)
room=json.loads((Path(__file__).resolve().parents[2]/'checks/results/granny-spawn-selector/standalone.json').read_bytes())
pack=b'test-only fixture';m=candidate['manager'];room.update(source=src,run=12,playerVersion='26.15',playerSha256=m['sha256'],host=m['package'],bytes=len(pack),sha256=pub.sha(pack))
pub.check_room_proof(room,m,src,12,pack)
for bad in (room|{'host':'previewroomtrial'},room|{'playerSha256':'0'*64},room|{'playedStops':room['playedStops'][:1]},room|{'disabled':room['enabled']},room|{'handleStopAndX':[[n,1119] for n in (3,1,4,2)]},room|{'enabled':room['enabled']|{'verified':'unchecked'}}):
    try:pub.check_room_proof(bad,m,src,12,pack)
    except ValueError:pass
    else:raise AssertionError('Accepted incompatible player, missing play or missing restore')
print('26.15 requires visible row authors and all four plays plus restoration on the exact player.')

# A green legacy update rehearsal does not prove that the new foreground prompt is early.
entry=copy.deepcopy(candidate);entry['manager'].update(versionName='26.16',versionCode=26016);entry['update']['to']='26.16';entry['sha256']['available-before-download.png']=sha
for key in ('announcedBeforeApk','installDisabledUntilVerified','knownOfferOnColdEntry','optOutAndManual'):
    try:pub.check_player_proof(entry)
    except ValueError:pass
    else:raise AssertionError('Missing 26.16 launch proof: '+key)
    entry['update'][key]=True
pub.check_player_proof(entry)
print('26.16 must announce before download, gate installation, remember the verified offer and respect opt-out.')

# Keep the issued uppercase receipts valid; require the new exact copy on newer players.
notice=copy.deepcopy(entry);notice['manager'].update(versionName='26.18',versionCode=26018)
notice['controlPosition'].update(afterSign=notice['controlPosition']['movedAt'],sensitivityChosen=566,sensitivityCold=566,sensitivityAfterSign=566)
notice['sha256']['mods-updated.png']=sha
marked=[s+', update available' for s in order[:2]];counts=['1 mod can be updated','2 mods can be updated']
notice['update'].update(to='26.18',markedBeforeUpdate=marked,modOfferCounts=counts)
pub.check_player_proof(notice)
for mismatch in (dict(modOfferCounts=[]),dict(modOfferCounts=['1 mods can be updated',counts[1]]),
                 dict(markedBeforeUpdate=entry['update']['markedBeforeUpdate']),dict(markedBeforeUpdate=marked+[order[-1]+', update available'])):
    try:pub.check_player_proof(notice|{'update':notice['update']|mismatch})
    except ValueError:pass
    else:raise AssertionError('Accepted the wrong count or a badge on the wrong library row')

native=copy.deepcopy(notice);native['manager'].update(versionName='26.19',versionCode=26019);native['update']['to']='26.19'
try:pub.check_player_proof(native)
except ValueError:pass
else:raise AssertionError('Release requires evidence from the shipping app, not just the fixture')
native['sha256']['published-mod-details.png']=sha;pub.check_player_proof(native)

room16=dict(room,playerVersion='26.16',titleFocusReturns=[],stockControlTitle=True);manager16=dict(m,versionName='26.16')
pub.check_room_proof(room16,manager16,src,12,pack)
focus=dict(stage='enabled',pid='312',stalled='306f848b06c07a0ab0d69b8537ea6d3f679152e6d0e22638e4cf7dc8d2eda2ac',visibleTitle='2'*64)
pub.check_room_proof(room16|{'titleFocusReturns':[focus]},manager16,src,12,pack)
for returns in (None,[focus,focus],[focus|{'visibleTitle':focus['stalled']}],[focus|{'stalled':'0'*64}]):
    try:pub.check_room_proof(room16|{'titleFocusReturns':returns},manager16,src,12,pack)
    except ValueError:pass
    else:raise AssertionError('Repeated, unknown or unresolved title freeze passed')

for missing in ('stockControlTitle','openedPause'):
    try:pub.check_room_proof(room16|{missing:False},manager16,src,12,pack)
    except ValueError:pass
    else:raise AssertionError('Missing '+missing+' was accepted')

# The room control starts from the stock game, not a successfully signed copy.
room18=dict(room16,playerVersion='26.18',captionSha256=[str(i)*64 for i in range(1,5)]);manager18=dict(manager16,versionName='26.18')
stock=dict(attempt=1,scores=[.99,.98,.95,.92],sha256='2'*64)
pub.check_room_proof(room18|{'stockControl':stock},manager18,src,12,pack)
for v in (None,True,stock|{'attempt':3},stock|{'attempt':True},stock|{'scores':[.99,.99,.76,.99]},stock|{'sha256':'missing'}):
    try:pub.check_room_proof(room18|{'stockControl':v},manager18,src,12,pack)
    except ValueError:pass
    else:raise AssertionError('Missing stock title evidence passed')

# Four different PNG hashes alone do not prove legible captions. Each scored
# mask in the signed device job must be bound to one of its actual played stops.
cap={'captionSha256':[str(i)*64 for i in range(1,5)]}
rows=[dict(title=f'Observed stop-{i}-caption',message=json.dumps({'source':h})) for i,h in enumerate(cap['captionSha256'],1)]
def match_note(v):return dict(title='Four reviewed caption matches',message=json.dumps(v))
assert pub.check_caption_review(rows+[match_note([.9]*4)],cap)==[.9]*4
for bad in (rows,rows+[match_note([1]*3)],rows+[match_note([.77]*4)],rows[1:]+[match_note([1]*4)],rows+rows+[match_note([1]*4)]):
    try:pub.check_caption_review(bad,cap)
    except ValueError:pass
    else:raise AssertionError('Accepted an unreviewed caption')

# The published 26.17 measurement predates the thermal label. Future receipts
# must include both full stock regions for every take; no speedup is required.
old_dir=Path(__file__).resolve().parents[2]/'checks/results/mod-studio/v26.17'
manager=json.loads((old_dir/'record.json').read_bytes())['manager']
record=json.loads((old_dir/'benchmark.json').read_bytes())
pub.check_budget_proof(record,manager,record['source'],record['run'])
future=manager|dict(versionName='26.18')
for w in record['conditions'].values():w['optionsIoU']=dict(continueButton=.88,heading=.97)
pub.check_budget_proof(record,future,record['source'],record['run'])
for bad in (None,{},dict(heading=1),dict(continueButton=.76,heading=.99),dict(heading=.7,continueButton=.95)):
    record['conditions']['B1']['optionsIoU']=bad
    try:pub.check_budget_proof(record,future,record['source'],record['run'])
    except ValueError as e:assert 'B1' in str(e)
    else:raise AssertionError('A covered/missing Options control passed')
print('26.18 additionally requires separate readable Continue and Options regions on all four takes.')

record['conditions']['B1']['optionsIoU']=dict(heading=.95,continueButton=.91)
for w in record['conditions'].values():w['grannyEnabled']=False
candidate=future|dict(versionName='26.19');pub.check_budget_proof(record,candidate,record['source'],record['run'])
for val in (True,None,0):
    record['conditions']['B2']['grannyEnabled']=val
    try:pub.check_budget_proof(record,candidate,record['source'],record['run'])
    except ValueError as e:assert 'opponent' in str(e)
    else:raise AssertionError('Unequal or unknown opponent setting passed')
