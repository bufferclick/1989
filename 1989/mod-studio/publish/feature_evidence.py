"""Additional release gates for players that promise retained controls and quiet startup.
These are exact-source side-by-side device fixtures, not substitutes for the stable
APK identity, actual signed-game upgrade, or production OTA checks.
"""
import json,math,re
from pathlib import Path
from statistics import median
from upgrade_pair import edition_code
from run_evidence import outputs

CHECKS={
    'skin-device':('skin','installed-skin-observations','Installed Granny visuals'),
    'better-controls':('controls','better-controls-gameplay','Better Controls in game'),
    'settings-file':('settings','observed-settings-file','Portable global settings'),
    'boot-check':('startup','observed-startup','Boot comparison'),
}
NEXT_CHECKS={
    'mixed-profiles':('mixed','mixed-mod-gameplay','Mixed visual and controls game'),
    'native-catalogue':('catalogue','native-catalogue-observation','Native catalogue on Android'),
}

EDITION21={'menu-interaction': ('menu / device', 'signed-settings-check_menu', 'Menu transitions and selected graphics'), 'song-files': ('songs / device', 'signed-settings-check_tracks', 'Installed song selection')}

EDITION23={'touch-mods':('touch','installed-touch-mods','Installed touch ownership')}

def checks_for(edition):
    # Never retroactively require a future feature from the immutable public 26.18.
    if edition_code(edition)>=26023:return CHECKS | NEXT_CHECKS | EDITION21 | EDITION23
    if edition_code(edition)>=26021:return CHECKS | NEXT_CHECKS | EDITION21
    return CHECKS | NEXT_CHECKS if edition_code(edition)>26018 else CHECKS


def require(ok,why):
    if not ok:raise ValueError(why)


def all_six_appearance(row):
    names=('Move','Pause','Crouch','Interact','Drop','Use')
    size,alpha=row['scale'],row['opacity']
    require(type(size) is int and type(alpha) is int and 145<=size<=170 and 50<=alpha<=80 and
            row.get('appliedAppearance')==dict.fromkeys(names,[size,alpha]),
            'Apply to all did not retain the selected size and opacity on all six controls')


def audition_comparison(row):
    ab=row['auditions'];chosen,original=ab['selected'],ab['original'];playing=original['playing']
    require(row.get('installedAndPendingLabels') and len(ab['titleAroundPage'])==2 and min(ab['titleAroundPage'])>=5,
            'Missing installed/pending labels or audible title before and after the quiet comparison page')
    require(chosen['before']['title']==chosen['before']['background']==0 and chosen['mixedWindows']==0 and chosen['longest']['title']==0 and
            chosen['longest']['background']>=5 and chosen['stock']['peak']<.35, 'Selected did not play the distinct draft by itself')
    require(original['before']['title']==original['before']['background']==0 and original['longest']['title']==original['longest']['background']==0 and
            original['audible']>=5 and original['stock']['peak']>=.65 and original['stock']['beforeTap']<.35 and
            original['stock']['atMs']>=1200 and original['fromMs']>=1200, 'Original was silent, mixed or already playing')
    require(playing['windows']==20 and playing['longest']['title']==playing['longest']['background']==0,
            'Missing complete isolated Original onset')
    stop=ab['stop'];require(stop['stock']['peak']==ab['stopStockPeak']<.35 and stop['longest']==dict.fromkeys(('title','background','chase'),0) and
            stop['tail']['windows']==20 and stop['tail']['audible']==0,'Missing actual quiet Stop tail')


def contact_readback(modes, *, both_faces=False):
    origin=(210,522)
    def near(p,q,r):return isinstance(p,(list,tuple)) and len(p)==2 and math.dist(p,q)<r
    for k,zone in [('stick','left'),('both','right')]:
        s=modes[k]['stick'];target={'left':(492,570),'right':(1010,536)}[zone]
        require(all(near(s.get('down',{}).get(case),target if case==zone else origin,8) for case in ('normal','left','right')) and
                near(s.get('beforeCancel'),target,8) and near(s.get('cancelled'),origin,6),'Missing floating centre at DOWN or restoration at CANCEL')
        if both_faces:
            ring=s.get('ring',{})
            require(all(.62<=ring.get(f,-1)<=1 for f in ('rest','mounted','beforeCancel','restored')) and .36<=ring.get('held',-1)<=1 and
                    all(0<=ring.get(f,2)<.32 for f in ('duplicate','leftBehind')),'The outer ring did not follow DOWN, stay put during the drag, and restore on UP/CANCEL')
    for k in ('buttons','both'):
        b=modes[k]['button'];tracks=b.get('lookTracks',{});owner=tracks.get('ownerLook',{}).get('dx',0);after=tracks.get('afterLift',{}).get('dx',0)
        require(0<=b.get('nonOwnerPan',99)<2.5 and min(abs(owner),abs(after))>6 and owner*after<0,'Later look contact stole the camera or released the first finger')
    walk=modes['both'].get('simultaneous',{});centers=walk.get('heldCenters',{})
    require(walk.get('postureChanged') is True and walk.get('afterPostureScale',0)>1.003 and walk.get('look',{}).get('pixels',0)>6 and
            all(near(centers.get(k),(210,498),7) for k in ('advancing','preCrouch','postCrouch','stillWalking')) and near(centers.get('walkEnded'),origin,6),'No continuous walk through a separate posture click and look')


def saved_origin_readback(row):
    pts=row.get('centres',{});ring=row.get('ring',{});start=row.get('edited')
    def point(x):return isinstance(x,(list,tuple)) and len(x)==2 and all(type(v) in (float,int) and 0<=v<lim for v,lim in zip(x,(1440,720)))
    require(point(start) and point(row.get('original')) and math.dist(row['original'],start)>120 and
            all(point(pts.get(k)) and math.dist(start,pts[k])<6 for k in ('rest','still','savedRestore')),'Missing native saved origin or restored release')
    down=pts.get('savedDown');held=pts.get('savedHeld')
    require(point(down) and math.dist(down,(1010,536))<8 and point(held) and abs(held[0]-down[0])<8 and held[1]<down[1]-12 and row.get('heldScale',0)>1.003 and
            all(.62<=ring.get(k,-1)<=1 for k in ('mounted','restored')) and 0<=ring.get('duplicate',2)<.32,'Missing both faces and walk from native saved origin')


def observed(kind,row):
    built_in=edition_code(row.get('edition','26.18'))>=26020
    if kind=='skin-device':
        views=row['views'];overview=row['overview'];apks=row['apks'];cases={'empty','narrow','wide','restored'}
        require(row['isolatedView']=='upperBody' and set(views)==set(overview)==cases and set(apks)=={'original','empty','narrow','wide','restored','disabled'},'Missing installed visual case')
        for v in (views,overview):
            for k in ('narrow','wide','restored'):
                o=v[k];areas=o['foregroundAreas'];change=o['changedShapePixels']
                require(len(areas)==o['frames']>=4 and all(type(a) is int and 100<a<160*144*.76 for a in areas) and type(change) is int and 60<change<=80*80,'Missing moving '+k+' silhouette')
            e=v['empty'];areas=e['foregroundAreas'];require(len(areas)==e['frames']>=6 and e['samplePixels']==160*144 and all(type(x) is int and 0<=x<=e['samplePixels'] for x in areas),'Missing paired whole-inset blank control')
            require(median(v['wide']['foregroundAreas'])>1.3*median(v['narrow']['foregroundAreas']),'Not two distinguishable installed meshes')
        require(max(views['empty']['foregroundAreas'])<=65,'Blank geometry did not isolate the upper body')
        require(overview['empty']['frames']==views['empty']['frames'] and max(overview['empty']['foregroundAreas'])<.65*min(median(overview[k]['foregroundAreas']) for k in ('narrow','wide')),'Unrelated geometry dominates the whole-body measurement')
        require(row['otherOriginalObjectsChecked']>=row['physicsAndAnimationObjects']>10 and len({apks[k] for k in ('narrow','wide','empty')})==3 and all(re.fullmatch(r'[a-f0-9]{64}',h) for h in apks.values()),'Missing installed comparison, original bindings or restoration')
        if edition_code(row.get('edition','26.18'))>26020 or 'reportedModel' in row:
            if edition_code(row['edition'])>=26021:
                tasks=row.get('pickerHandoff',{});require(tasks.get('playerTask',0)>0 and tasks['playerTask']==tasks.get('returnedTask')!=tasks.get('gameTask') and tasks.get('gameTask',0)>0 and
                    tasks.get('originalPid',0)>0 and tasks.get('updatedPid',0)>0 and tasks['originalPid']!=tasks['updatedPid'],'Missing independent player task and cold updated game after picker')
            g=row['reportedModel'];require(g['input']=='eb55994258405808b362f47678079ee673c6f9606a5c36c210455ee2ee22a801' and re.fullmatch(r'[a-f0-9]{64}',g['installed']) and g['installed'] not in apks.values() and g['embeddedSantaHat'] and g['stockShader'],'Missing installed reported character and material check')
            require(all(g['views'][v]['frames']>=4 and g['views'][v]['changedShapePixels']>60 for v in ('upperBody','overview')),'Reported model did not animate in both views')
            # Preserve historical 26.20 receipts. A future issue must also carry
            # the separate atlas-region and attachment readback from the signed APK.
            if edition_code(row['edition'])>26020 or 'parts' in g:
                parts=g.get('parts',{});expected={'body':'skinned','eyes':'Bip01 Head','hat':'Bip01 Head','key':'Bip01 Neck','rope':'Bip01 Neck','prop':'Bip01 R Hand'}
                require(isinstance(parts,dict) and set(parts)==set(expected),'Missing reported model parts')
                for part,bone in expected.items():
                    record=parts[part]
                    require(isinstance(record,dict) and record.get('attachment')==bone and all(type(record.get(k)) is int and record[k]>0 for k in ('vertices','triangles')) and record['vertices']>=20,'Missing installed geometry or incorrect attachment: '+part)
                require(1700<sum(r['vertices'] for r in parts.values())<=4096 and 4000<sum(r['triangles'] for r in parts.values())<=8192,'Installed reported geometry outside its verified slot')
        if edition_code(row.get('edition','26.18'))>=26023:
            for k,h,t in [('dio','073fda345520596999b188d8d0d9694d5c3f6ebca329a00eb9a3c22ccdddfb34',5184),('hierophant','f53f804597529ae480d1e11a3c67114cf010efe0863ebeab0b6ba0f18df0078e',2569)]:
                trial=row['jojo'][k];m=trial['mesh']
                if edition_code(row['edition'])>26023 or 'twoSidedOpaque' in m:
                    require(m.get('twoSidedOpaque') is True,'Missing double-sided painted character surface')
                    if k=='dio':t=5186  # All authored triangles, with UV seams retained.
                require(trial['input']==h and re.fullmatch('[0-9a-f]{64}',trial['installed']) and m['triangles']==t and 1800<m['weightedVertices']<=4096 and m['bones']>=15 and m['atlas'] is True and all(trial['views'][v]['frames']>=4 and trial['views'][v]['changedShapePixels']>60 for v in ('overview','upperBody')),'Missing installed, moving JoJo visual: '+k)
    elif kind=='boot-check':
        if edition_code(row.get('edition','26.18'))>=26022:
            starts=row.get('coldObservations',{})
            require(row.get('firstPlayAtReady')==dict.fromkeys(('skipped','without-stats'),True),'Missing first Play on a recorded cold launch')
            if row.get('loadingPresentation')=='caption-only':
                counts=row.get('captionOnlyFrames',{})
                require(isinstance(counts,dict) and set(counts)=={'skipped','without-stats'} and all(type(n) is int and n>0 for n in counts.values()) and
                        'loadingStrip' not in row and all(starts.get(k,{}).get('captionRevealed') is True and 'activityPanel' not in starts[k] for k in ('signed','signedWithoutStats')),
                        'Missing observed text-only loading caption or automatic reveal')
                paths=('signed','signedWithoutStats')
                if edition_code(row['edition'])>26023 or any('handsFree' in starts[k] for k in paths):
                    for k in paths:
                        witness=starts[k].get('handsFree') or {};require(isinstance(witness,dict),'Invalid cold caption observation');ms=witness.get('visibleMs')
                        require(witness.get('reason') in ('scene','title','deadline') and type(ms) is int and 0<=ms<=5500 and witness.get('beforeFirstTouch') is True,
                                'Caption did not clear automatically on the recorded cold launch: '+k)
            else:  # The immutable public 26.22 APK had a strip. Its evidence stays distinct.
                require(row['edition']=='26.22' and 'loadingPresentation' not in row and all(starts.get(k,{}).get('activityPanel') is True for k in ('signed','signedWithoutStats')),'Missing historical loading window')
                require(set(row['loadingStrip'])=={'skipped','without-stats'} and all(0<lo<hi and hi-lo>=12 for lo,hi in row['loadingStrip'].values()),'Missing observed loading strip advancement')
        if edition_code(row.get('edition','26.18'))>=26021:
            require(row.get('renderedCaption')==dict.fromkeys(('skipped','without-stats'),'wait a sec :3'),'Missing rendered loading caption')
        def cold(r,visible):return r['sampleHz']==6 and r['stockMatches']>=2 and r['signedFrames']>=2 and (r['signedMatches']>=2 if visible else r['signedMatches']==0)
        require(cold(row['unity'],False) and cold(row['withoutStats'],False) and row['emulatedBatteryC']==[31.6,35.7],'Missing cold comparison or visible battery readings')
        if built_in:
            require(row.get('builtInWithZeroMods') is True and row['stockPlaylist']==[['',2.0],['DVloperskylt3',2.0],['OmGiCredit_GrannyProjects',3.5]] and
                    row['installedSplashFlags']==[True,True] and len(row['installedPlaylist'])==1 and row['installedPlaylist'][0][0]=='' and abs(row['installedPlaylist'][0][1]-.04)<1e-6 and
                    len(row['scores'])==2 and all(s['stockMatches']>=2 and s['signedPeak']<.70 for s in row['scores']),'Missing mandatory quiet boot with zero enabled mods')
        else:require(cold(row['restored'],True) and row['creditsUpdate']==['1.0','1.1'],'Missing historical Credits pack update and off control')
    elif kind=='touch-mods':
        require(edition_code(row['edition'])>=26023,'Different touch edition')
        modes=row['modes'];require(set(modes)=={'buttons','stick','both'} and len({m['game'] for m in modes.values()})==3 and all(re.fullmatch('[a-f0-9]{64}',m['game']) for m in modes.values()),'Missing independent signed games')
        for k in ('buttons','both'):
            b=modes[k]['button'];require(b['drag']<2.5 and b['secondLook']>6 and b['emptyLook']>6 and b['postureChanged'] is True,'Button drag captured camera, or look/button no longer works')
        for k,zone in [('stick','left'),('both','right')]:
            b=modes[k]['stick'];other='right' if zone=='left' else 'left';require(b['zone']==zone and b['normal']<-12 and b[zone]<-12 and abs(b[other])<5 and b['releasedError']<6 and b['heldScale']>1.003,'Missing normal stick, configured zone or independent movement')
        protocol=row.get('touchProtocol',1)
        require(type(protocol) is int and protocol in (1,2,3) and (edition_code(row['edition'])<=26023 or protocol==3),'Missing both-face touch observations')
        if protocol>=2:contact_readback(modes,both_faces=protocol==3)
        if 'savedStockStick' in modes['both'] or edition_code(row['edition'])>26023:
            saved_origin_readback(modes['both'].get('savedStockStick',{}))
    elif kind=='settings-file':
        s=row['sensitivity'];layout=row['layout'];require(s['group'] in ('integers','decimals') and abs(s['differentThumb']-s['importedThumb'])>60 and abs(s['importedThumb']-layout['sensitivityChosen'])<=2 and math.dist(row['differentStick'],row['restoredStick'])>120 and math.dist(row['restoredStick'],layout['movedAt'])<=6 and row['fullDocumentMatchedAfterColdLaunch'] and row['unknownKeyRejected'],'Missing independently changed and restored game controls')
    elif kind=='better-controls' and edition_code(row.get('edition','26.18'))>=26022:
        revised=edition_code(row['edition'])>=26023
        stick='savedStick' if revised else 'testStick';gear='savedGear' if revised else 'testGear'
        if revised:
            require(row.get('resetCancelledThenConfirmed') and row.get('slidersOnSelection') and row.get('fullViewport')==[1440,720] and math.dist(row['resetStick'],row['stockStick'])<=8,'Missing full board, transient inspector or confirmed in-game reset')
            faces=row['measuredFaces'];require(set(faces)=={'Move','Pause','Crouch'} and all(len(a)==len(b)==4 and a[2]-a[0]>20 and a[3]-a[1]>20 and max(abs(x-y) for x,y in zip(a,b))<=5 for a,b in faces.values()),'Gameplay and editor face sizes differ')
        all_six_appearance(row)
        require(row['liveRuntime'] and row['coldApk']==row['apk'] and re.fullmatch('[a-f0-9]{64}',row['apk']) and len(set(row['pids']))==2,'Missing cold live-control application on identical installed bytes')
        require(all(row[k] for k in ('oldLocationIgnored','coldHit','applyAllKeptCenters','portableLayoutRestored','stockEditorRestored')) and math.dist(row['stockStick'],row[stick])>150 and math.dist(row[stick],row['coldStick'])<=6 and math.dist(row['importedStick'],[.42*1440,.60*720])<=8 and math.dist(row['importedStick'],row['coldStick'])>120,'Missing saved/input/portable live layout')
        require(set(row['editorDrags'])=={'Move','Pause','Crouch','Interact','Drop','Use'} and all(len(xy)==2 and 0<xy[0]<1440 and 0<xy[1]<720 for xy in row['editorDrags'].values()),'Missing independent six-control drag observations')
        require(set(row['presetFaces'])=={'Joystick','Settings','Crouch','Main','Drop','Use'} and all(f['inkIoU']>=.78 and f['inkError']<35 for f in row['presetFaces'].values()),'Missing all six rendered faces')
        for k in (gear,'coldGear'):
            g=row[k];require(g['match']>.62 and abs(g['alpha']-row['opacity']/100)<.19 and abs(g['size']/row['stockGear']['size']-row['scale']/100)<.25 and math.dist(g['center'],row['stockGear']['center'])>200,'Missing size, opacity or position in gameplay')
    elif kind=='better-controls':
        if edition_code(row.get('edition','26.18'))>=26021:
            require(set(row.get('liveSelectors',[]))=={'Hand','StandCrouch','Drop','UseShoot','Joystick','Settings'},'Missing installed selectors and original callbacks')
            faces=row.get('presetFaces',{});require(set(faces)=={'Main','Settings','Crouch','Drop','Use','Joystick'} and all(.78<=f['inkIoU']<=1 and 0<=f['inkError']<35 for f in faces.values()),'Missing rendered original HUD faces in build preset')
        require(all(row[k] is True for k in ('oldLocationIgnored','enlargedPauseResponded','stockEditorRestored','portableLayoutRestored')) and math.dist(row['original'],row['moved'])>200 and math.dist(row['moved'],row['coldEditor'])<4 and re.fullmatch(r'Scale: 1[4-9]\d%',row['scale']) and re.fullmatch(r'Opacity: [4-8]\d%',row['opacity']),'Missing effective Unity button and portable editor profile')
        if edition_code(row.get('edition','26.18'))>26018:
            live=row.get('sameApkPosition') or {}
            require(bool(re.fullmatch(r'[a-f0-9]{64}',live.get('apk',''))) and live.get('coldApk')==live['apk'],
                    'Missing identical installed game before and after the native edit')
            points=[live.get(k) for k in ('stock','moved','cold','reset')]
            require(all(isinstance(p,(tuple,list)) and len(p)==2 and all(type(x) in (float,int) and 0<=x<limit for x,limit in zip(p,(1440,720))) for p in points), 'Missing measured gameplay stick center')
            stock,moved,cold,reset=points
            require(math.dist(stock,moved)>120 and math.dist(cold,moved)<=6 and math.dist(reset,stock)<=8,'Position failed to move, persist or reset in the same installed game')
    elif kind=='mixed-profiles':
        landmark=row.get('roomMap');require(landmark in (None,'mobile-1.3.3/landmarks') and (landmark is None or 'rooms' in row) and (edition_code(row.get('edition','26.18'))<=26023 or landmark),'Missing stock spawn table')
        fourth='Near old house door' if landmark else 'Sewer area'  # historical caption, not a room measurement
        require(row['sameSigner'] is True and type(row['selectedMesh']) is int and row['selectedMesh']>0 and row['selectedMesh']!=588 and row['roomStop']==3 and (row['rooms']==['Granny: Bedroom','Grandpa: '+fourth] if 'rooms' in row else 1220<row['x']<1245),'Missing installed mixed game or selector')
        if built_in:
            require(row['enabled']==['Custom-Music','Classic-Wake','Low-gravity','GrannyOptimized','Legacy-Granny','Fast-Intro','Granny-Spawn-Selector','Better-Controls','TEXTURES'] and
                    all(row.get(k) is True for k in ('leftOfShop','restoredActorAndRun','nextSignModesRestored')) and row['wakeClips']==3 and row['selectedTracks']==['title','chase'],'Missing nine-pack composition, retained sounds or next-sign restore')
        else:require(row['enabled']==['Legacy-Granny','Fast-Intro','Granny-Spawn-Selector','Better-Controls','No-Start-Credits','TEXTURES'] and
                     row['restoredBundle'] is True and .82<row['titleMaskIoU']<=1,'Missing historical mixed sign, picker or original asset restore')
        ids=[row[k] for k in ('game','hudSha256','pauseSha256')]
        require(len(set(ids))==3 and all(re.fullmatch(r'[a-f0-9]{64}',v) for v in ids),'Missing distinct installed game, HUD and Pause observations')
    elif kind=='menu-interaction':
        if edition_code(row.get('edition','26.18'))>=26022:
            b=row.get('browser',{});require(b.get('paintedActions')=={'Settings':True,'Close':True} and row.get('browserDetailBack') and row.get('unchangedStatus') and re.fullmatch('[a-f0-9]{64}',row.get('unchangedPlay','')) and all(b.get(k) is True for k in ('scrollRestored','loserNamedWinner','winnerNamedLoser')) and ((b.get('sceneTiles',0)>=4 and b.get('rendererSceneTiles',0)>=4) if edition_code(row['edition'])>=26023 else b.get('whiteSheet') is True),'Missing mod selection, scroll/conflict readback or install status')
        moves=row['transitions'];require(set(moves)=={'Mod Menu','Stats','More settings','Rendering API'} and all(t['displayFrames']>=6 and 0<t['maxTapGapMs']<650 and t['minBrightPercentile']>27 for t in moves.values()),'No verified transitions')
        require(row['captions']==['Auto','OpenGL ES 3'] and row['inactiveFov']==65 and len(set(row['fpsLimits']))==2 and row['coldGles3'] and row['openFrames']>=8,'Missing cold settings or advancing frames')
    elif kind=='song-files':
        if edition_code(row.get('edition','26.18'))>=26022:
            audition_comparison(row)
        c=row.get('clicks',{});level=row.get('mediaLevel',[])
        require(row.get('clickChannel')=='stereo downmix' and len(level)==2 and 0<level[0]<=level[1], 'Missing fixed emulator media level and output')
        require(set(c)=={'noTap','Play','Mod Menu','Close'} and c['noTap']['peak']<.35 and c['noTap'].get('fixtureTitleWindows',0)>=5 and
                all(c[k]['rate']==44100 and c[k]['beforeTap']<.35 and .65<=c[k]['peak']<=1. and c[k]['atMs']>=1200 for k in ('Play','Mod Menu','Close')), 'Missing full-cue match or audible no-tap control')
        require(row['selected']==dict(title='MP3 in .bin',background='FLAC',chase='AAC in M4A') and row['cancelAndBadKeptTitle'] and row['spiderClipRestored'] and row['allClicksMatched'],'Missing Files, kept track or restore check')
        require(all(v>=5 for v in row['audible'].values()) and set(row['audible'])=={'customTitle','retainedTitle','customBedroom'},'Missing title or gameplay output')
    elif kind=='native-catalogue':
        edition=row.get('edition');require(edition in ('26.19','26.20','26.21','26.22','26.23'),'No reviewed catalogue contract for this edition')
        folder='catalogue-26.20' if built_in else 'public-26.19'
        urls=json.loads((Path(__file__).resolve().parents[1]/'ci/fixtures'/folder/'site-files.json').read_bytes())
        first='buffer.performance-stats' if built_in else 'buffer.no-start-credits'
        paths=[urls[k] for k in (first,'buffer.better-controls','buffer.better-controls','buffer.double-saturation')]
        off='Performance Stats' if built_in else 'No Start Credits'
        if built_in:
            expected=['Custom-Music.roto','Unlock-All.roto']
            if edition_code(edition)>=26023:expected+=['Dynamic-Joystick.roto','No-Annoying-Controls.roto']
            require(row.get('publishedCards')==len(urls)+len(expected) and row.get('editionFiles')==expected,'Missing optional edition releases')
            paths += ['/'+n for n in row['editionFiles']]
            if edition_code(edition)>=26023:
                paths.append('/Better-Controls.roto');require(row.get('controlsUpdate')==['1.0','1.1'] and row.get('cancelledBeforeDownload') is True,'Missing reviewed Controls update')
        require(row.get('unlistedLegacyKept') is True and row.get('publishedModDetails') is True and row['siteCards']==len(urls)==(7 if built_in else 8) and row['verifiedPaths']==paths, 'Missing published mod page or unexpected private transfer')
        require(all(row[k] is True for k in ('retiredRowRemoved','retiredImportRefused','retainedOff','privateInstall','corruptFileRejected','websiteOlderReported','verifiedDowngradeDisabled','sharedDownloadsUnchanged')) and
                row['retainedOrder']==['Better Controls, By bufferclick, In use',off+', By bufferclick, Off','Legacy: Granny, By Buffer, In use'], 'Missing native library migration, private install or downgrade refusal')
    else:raise ValueError('Unknown fixture')


def check_selection(rows, source, edition):
    """Recheck the fixed set of feature receipts when restoring an offline handoff."""
    require(set(rows)==set(checks_for(edition)),'Incomplete feature selection')
    for field in ('run','job','artifact'):
        ids=[r[field] for r in rows.values()]
        require(all(type(i) is int and i>0 for i in ids) and len(set(ids))==len(rows),'Ambiguous feature '+field)
    for kind,r in rows.items():
        row=r['observation']
        require(re.fullmatch('sha256:[a-f0-9]{64}',r['digest']) and (row['edition'],row['source'],row['run'])==(edition,source,r['run']),'Foreign feature observation: '+kind)
        observed(kind,row)


def check_runs(get,repo,branch,source,edition):
    items=get(f'actions/runs?head_sha={source}&event=push&per_page=100')['workflow_runs'];result={}
    for kind,(job,archive,title) in checks_for(edition).items():
        hits=[r for r in items if (r['path'],r['head_sha'],r['head_branch'],r['head_repository']['full_name'],r['event'])==(f'.github/workflows/1989-{kind}.yml',source,branch,repo,'push')]
        require(len(hits)==1 and hits[0]['conclusion']=='success','Missing exact-source passing '+kind+' workflow');r=hits[0];jobs,arts=outputs(get,'actions/runs/'+str(r['id']),r,{job},{archive:job});j=jobs[job];a=arts[archive]
        require(not a['expired'] and re.fullmatch(r'sha256:[a-f0-9]{64}',a['digest']) and j['head_sha']==source,'Missing observed '+archive)
        rows=[json.loads(x['message']) for x in get(f"check-runs/{j['id']}/annotations?per_page=100") if x['title']==title];require(len(rows)==1,'Missing distinct '+title);row=rows[0]
        result[kind]=dict(run=r['id'],job=j['id'],artifact=a['id'],digest=a['digest'],observation=row)
    check_selection(result,source,edition)
    return result


def announce(kind, record, edition, source, run):
    """Print exactly one gate receipt in a separate, successful workflow step."""
    require((record['edition'],record['source'],record['run'])==(edition,source,run),'Foreign device report')
    observed(kind,record)
    return '::notice title='+(CHECKS|NEXT_CHECKS|EDITION21|EDITION23)[kind][2]+'::'+json.dumps(record,separators=(',',':'))


if __name__=='__main__':
    import argparse,os
    from pathlib import Path
    parser=argparse.ArgumentParser();parser.add_argument('kind',choices=CHECKS|NEXT_CHECKS|EDITION21|EDITION23);parser.add_argument('report',type=Path);args=parser.parse_args()
    require(0<args.report.stat().st_size<64*1024,'Missing or oversized device report')
    print(announce(args.kind,json.loads(args.report.read_bytes()),(Path(__file__).resolve().parents[1]/'version.txt').read_text().strip(),os.environ['GITHUB_SHA'],int(os.environ['GITHUB_RUN_ID'])),flush=True)
