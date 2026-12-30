"""Review named game screenshots from one pinned Android job, without unpacking its archive."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {
    'skin': ('1989-skin-device', 'skin', 'installed-skin-observations'),
    'budget': ('1989-mod-studio', 'rooms / budget', 'render-budget-benchmark'),
    'budget-rehearsal': ('1989-budget-comparison', 'compare', 'stats-frame-comparison-not-an-apk'),
    'retention': ('1989-mod-studio', 'build', 'populated-save-retention'),
    'hunt': ('1989-game-settings-device', 'device', 'signed-settings-check_hunt'),
    'settings': ('1989-settings-file', 'settings', 'observed-settings-file'),
    'startup': ('1989-boot-check', 'startup', 'observed-startup'),
    'controls': ('1989-better-controls', 'controls', 'better-controls-gameplay'),
    'menu': ('1989-menu-interaction', 'menu / device', 'signed-settings-check_menu'),
}
REPO = 'bufferclick/1989'
BRANCH = 'arena/8537d727-captest'


def get(route):
    return subprocess.check_output(['gh', 'api', f'repos/{REPO}/{route}'], timeout=60)


def verified_archive(row):
    workflow, name, archive = PROFILES[row['profile']]
    kind = row.get('inspection', 'last-frame')
    inspections = {'skin': {'last-frame', 'whole-body', 'paired-models'},
                   'retention': {'last-frame', 'retention-stop', 'populated-stats'}, 'budget': {'last-frame', 'cold-title'}, 'budget-rehearsal': {'first-play-stop'}, 'startup': {'post-export-play'}, 'hunt': {'hunt-cue'}, 'settings': {'pause-slider','visuals-knobs'}, 'controls': {'live-hud','save-handoff','controls-board'}, 'menu': {'library-screen'}}
    assert kind in inspections[row['profile']]
    # A displayed library or paired visual comparison must come from a passing job.
    conclusion = 'success' if kind in ('paired-models','library-screen','controls-board') else 'failure'
    assert type(row['run']) is int and type(row['job']) is int and type(row['archive']) is int
    assert re.fullmatch('[a-f0-9]{40}', row['source']) and re.fullmatch('sha256:[a-f0-9]{64}', row['digest'])
    route = f"actions/runs/{row['run']}"
    run = json.loads(get(route)); attempt = run['run_attempt']
    assert (run['head_repository']['full_name'], run['head_branch'], run['head_sha'], run['path'], run['event']) == (
        REPO, BRANCH, row['source'], f'.github/workflows/{workflow}.yml', 'push')
    # The ordinary build uses a separate AVD and can run for another half hour.
    # A completed failed retention step cannot turn into a passing receipt.
    # Judge a build-time Stats capture by its completed step. A later failure
    # in an independent trial cannot invalidate the artifact OR qualify the run.
    stats_step=kind=='populated-stats'
    running=kind in ('retention-stop','populated-stats') and run['status']=='in_progress'
    completed={'success','failure'} if stats_step else {conclusion}
    assert running or run['conclusion'] in completed
    if kind in ('cold-title','first-play-stop','post-export-play','populated-stats'):
        # Pin the execution as well as the run. Repeats have their own devices
        # and identically named archives.
        assert type(row['attempt']) is int and 1 <= row['attempt'] <= attempt
        attempt=row['attempt']
    job, = [j for j in json.loads(get(f'{route}/attempts/{attempt}/jobs'))['jobs'] if j['id'] == row['job']]
    assert job['run_id']==row['run'] and job['run_attempt']==attempt
    assert job['head_sha'] == row['source'] and job['name'] == name
    assert job['conclusion'] in completed or (running and job['status']=='in_progress')
    if row['profile']=='retention':
        step_name=('Update the public populated Stats game and play from the installer' if stats_step else
                   'Retain a populated public save across both in-place updates')
        step,=[s for s in job['steps'] if s['name']==step_name]
        assert step['status']=='completed' and step['conclusion']==('success' if stats_step else 'failure')
        if stats_step and row.get('includePlainStop'):
            plain,=[s for s in job['steps'] if s['name']=='Retain a populated public save across both in-place updates']
            assert plain['status']=='completed' and plain['conclusion']=='failure'
        if kind=='retention-stop' or stats_step:
            upload,=[s for s in job['steps'] if s['name']=='Keep the retention result and Shop frames (no APK or settings documents)'];assert upload['conclusion']=='success'
    a, = [a for a in json.loads(get(route+'/artifacts'))['artifacts'] if a['id'] == row['archive']]
    assert (a['name'], a['digest']) == (archive, row['digest']) and not a['expired']
    if kind=='retention-stop' or stats_step:assert step['completed_at']<=a['created_at']<=upload['completed_at']
    else:assert job['started_at']<=a['created_at']<=job['completed_at']
    # Successful controls trials also contain the cold and imported HUD recordings.
    # A late benchmark stop can contain the completed A1, B1 and B2 captures.
    cap = (64 if kind == 'cold-title' else 40 if kind in ('controls-board','first-play-stop','post-export-play') else 32) << 20
    assert 0 < a['size_in_bytes'] < cap
    data = get(f"actions/artifacts/{a['id']}/zip")
    assert len(data) == a['size_in_bytes'] and 'sha256:'+hashlib.sha256(data).hexdigest() == row['digest']
    return data


def member(z, name, byte_limit):
    files = [e for e in z.infolist() if e.filename == name]
    if len(files) != 1 or not 0 < files[0].file_size < byte_limit:
        raise ValueError('Missing, ambiguous or oversized game observation: ' + name)
    return z.read(files[0])


def measured(z, name, box):
    from PIL import Image
    data = member(z, name, 4 << 20)
    with Image.open(io.BytesIO(data)) as im:
        if im.format != 'PNG' or im.size != (1440,720):
            raise ValueError('Expected a full landscape game PNG')
        crop = im.convert('RGB').crop(box)
    mask = Image.new('L', (160,144))
    mask.putdata([0 if g > 140 and g > max(r,b)+70 else 255 for r,g,b in crop.resize(mask.size).getdata()])
    return crop, mask, hashlib.sha256(data).hexdigest()


def overview(z, body):
    """Recount the entire original inset, *before* downsampling for display.

    The filenames and camera coordinates are fixed for the single-camera trial;
    a receipt cannot direct us to read arbitrary contents. No images are inferred
    from the models. Area includes accessory geometry, even with the blank mesh.
    """
    import base64
    from PIL import ImageChops
    box = (968,53,1394,407)
    def frame(name):return measured(z,name,box)

    result = {}
    for choice in ('narrow','wide','empty'):
        first = choice + ('-motion.png' if choice == 'empty' else '-actor.png')
        crop, mask, digest = frame(first)
        count = mask.histogram()[255]; row = dict(member=first, pngSHA256=digest, box=box, foreground=count)
        if choice == 'empty':
            low, high = body['emptyForegroundRange']
            if not 65 < low <= count <= high:
                raise ValueError('Last blank frame does not reproduce the failed negative')
        else:
            if count != body[choice]['foregroundAreas'][0]:
                raise ValueError('First frame and reported area disagree: '+choice)
            _, last, last_hash = frame(choice+'-motion.png')
            row.update(lastPngSHA256=last_hash, firstToLastChanged=ImageChops.difference(mask,last).histogram()[255])
        crop.thumbnail((192,160)); f = io.BytesIO(); crop.save(f,'JPEG',quality=65)
        row['jpeg'] = base64.b64encode(f.getvalue()).decode(); assert len(row['jpeg']) < 5200
        result[choice] = row
    return result


def paired(z, selection, target):
    """Compare eight real inset counts and the installed report to the selected job.

    Fixed filenames only. The first accepted frames for each positive view and
    the final consecutive blank frame were saved by the device itself. They are
    not illustrations built from the report or from the input GLBs.
    """
    import base64
    sys.path[:0] = [str(ROOT/'skin-studio'), str(ROOT/'mod-studio/publish')]
    from viewports import pixel_box
    from feature_evidence import observed
    run=selection['features']['skin-device'];record=run['observation']
    assert (run['run'],run['job'],run['artifact'],run['digest'],selection['source']) == tuple(target[k] for k in ('run','job','archive','digest','source'))
    assert (record['run'],record['source'],record['edition']) == (run['run'],target['source'],selection['editionUnderTest'])
    if json.loads(member(z,'skin-game.json',64 << 10)) != record:
        raise ValueError('Archive report differs from selected Android observations')
    observed('skin-device',record)
    result = {}
    for choice in ('narrow','wide','empty','restored'):
        for view, series in [('overview','overview'),('upperBody','views')]:
            name = 'empty-actor.png' if choice=='empty' else f'{choice}-{view}-actor.png'
            box=pixel_box(view,1440,720);crop,mask,h=measured(z,name,box);count=mask.histogram()[255]
            if count != record[series][choice]['foregroundAreas'][-1 if choice=='empty' else 0]:
                raise ValueError('Captured area differs: '+choice+' '+view)
            row=dict(member=name,pngSHA256=h,box=box,foreground=count)
            # Eight views must fit in one step (ten notices, 4096 chars each).
            # Keep the native aspect of the entire inset; recount before JPEG.
            for bound in ((208,160),(144,120),(96,80)):
                crop.thumbnail(bound)
                for quality in (65,50,35):
                    f=io.BytesIO();crop.save(f,'JPEG',quality=quality);data=f.getvalue()
                    message=json.dumps(row|dict(thumbnailSHA256=hashlib.sha256(data).hexdigest(),jpeg=base64.b64encode(data).decode()),separators=(',',':'))
                    if len(message)<=3900:break
                if len(message)<=3900:break
            assert len(message)<=3900
            result[choice+' '+view]=message
    return result


def hunt_cue(z, row):
    """Inspect the three frames the runner saved around its first audible cue.
    Reuse the original HUD matcher at native resolution. Don't turn a diagnostic
    image or an audio-only hit into a passing encounter test.
    """
    import base64
    from PIL import Image
    from play_menu import labels_match
    report = json.loads(member(z, 'hunt-output.json', 128 << 10))
    assert (report['source'], report['run']) == (row['source'], row['run'])
    trials = report['trials']; opponent = trials['customOpponent']
    assert set(trials) == {'stock', 'customAlone', 'customOpponent', 'restored'}
    assert opponent['apk'] == trials['customAlone']['apk'] and opponent['options'] == {'granny': True, 'music': True}
    maxima = {k: max(b['chase'] for b in t['blocks']) for k,t in trials.items()}
    # check_hunt.py saves exactly the first block with at least five consecutive
    # matches. Never pick a nicer image from a later block or a negative control.
    index, block = next((i,b) for i,b in enumerate(opponent['blocks'], 1) if b['chase'] >= 5)
    print('::notice title=Hunt cue block::'+json.dumps(dict(block=index, output=block, longestByCase=maxima)),flush=True)
    with Image.open(ROOT/'checks/results/mobile-1.3.3/catalog-pages/after-tips-50.png') as reference:
        hud = reference.convert('L')
    for state, suffix in [('beforeHUD','before-cue'), ('duringHUD','cue'), ('afterHUD','after-cue')]:
        raw = member(z, 'hunt-customOpponent-'+suffix+'.png', 4 << 20)
        with Image.open(io.BytesIO(raw)) as frame:
            assert frame.format == 'PNG' and frame.size == (1440,720)
            assert bool(labels_match(raw, hud, ((32,32,94,92),(136,96,194,228)))) is block[state]
            small = frame.convert('RGB')
        for width in (352,288,224,160,112):
            small.thumbnail((width,width//2))
            buf = io.BytesIO(); small.save(buf,'JPEG',quality=56); jpeg = buf.getvalue()
            if len(jpeg) <= 5700: break
        payload = base64.b64encode(jpeg).decode(); assert len(payload) <= 7600
        info = dict(matchedHUD=block[state], pngSHA256=hashlib.sha256(raw).hexdigest(), thumbnailSHA256=hashlib.sha256(jpeg).hexdigest())
        for n in range(0,len(payload),2700):
            # At most nine notices plus the block summary; no full-size image or audio.
            metadata = info if n == 0 else {}
            print('::notice title=Hunt frame '+state+'::'+json.dumps(dict(metadata,offset=n,jpeg=payload[n:n+2700]),separators=(',',':')),flush=True)


def pause_slider(z):
    """Review only the observed Pause panel before and after the foreground drag.
    No documents, logs, arbitrary archive paths, or manufactured input frames.
    """
    import base64
    from PIL import Image, ImageChops, ImageStat
    images=[]
    for name in ('sensitivity-before.png','sensitivity-changed-unchanged.png'):
        data=member(z,name,4<<20)
        with Image.open(io.BytesIO(data)) as im:
            assert im.format=='PNG' and im.size==(1440,720)
            image=im.convert('RGB');images.append(image)
        panel=image.crop((350,130,1090,275));panel.thumbnail((455,90))
        stream=io.BytesIO();panel.save(stream,'JPEG',quality=68);jpeg=stream.getvalue();payload=base64.b64encode(jpeg).decode();assert len(payload)<=11000
        for at in range(0,len(payload),2800):
            meta={} if at else dict(pngSHA256=hashlib.sha256(data).hexdigest(),thumbnailSHA256=hashlib.sha256(jpeg).hexdigest())
            print('::notice title=Pause panel '+name+'::'+json.dumps(dict(meta,offset=at,jpeg=payload[at:at+2800]),separators=(',',':')),flush=True)
    diff=ImageChops.difference(*images).convert('L')
    print('::notice title=Pause drag comparison::'+json.dumps({key:round(ImageStat.Stat(diff.crop(box)).mean[0],3) for key,box in [('sensitivity',(413,198,623,239)),('volume',(809,198,1030,239)),('panel',(350,130,1090,275)),('room',(1150,40,1390,310))]}),flush=True)


def landscape_screen(z, name, title, *, max_bytes=26000):
    """One named device frame from the matching verified profile. No APK or settings document."""
    import base64
    from PIL import Image
    png=member(z,name,4<<20)
    with Image.open(io.BytesIO(png)) as im:
        assert im.format=='PNG' and im.size==(1440,720)
        page=im.convert('RGB')
    # Actions retains at most ten notice annotations from this step. Fit the
    # entire legible frame within that budget; partial JPEGs aren't evidence.
    for width,q in [(960,70),(864,67),(768,62),(688,59),(592,55),(512,52),(432,50)]:
        preview=page.resize((width,width//2),Image.Resampling.LANCZOS)
        out=io.BytesIO();preview.save(out,'JPEG',quality=q,optimize=True);data=out.getvalue()
        if len(data)<=max_bytes:break
    assert len(data)<=max_bytes<=26000
    encoded=base64.b64encode(data).decode('ascii')
    meta=dict(original=hashlib.sha256(png).hexdigest(),jpegSHA256=hashlib.sha256(data).hexdigest(),bytes=len(data))
    for at in range(0,len(encoded),3500):
        print('::notice title='+title+'::'+json.dumps(dict(meta if at==0 else {},offset=at,jpeg=encoded[at:at+3500]),separators=(',',':')),flush=True)


def live_hud(z, *, handoff=False):
    """Named captures around Test/Save; no custom paths or saved documents."""
    import base64
    from PIL import Image
    names=('live-before-save.png','controls-failure.png') if handoff else ('original-controls.png','live-drag-and-appearance.png','live-before-save.png')
    for name in names:
        data=member(z,name,4<<20)
        with Image.open(io.BytesIO(data)) as im:
            assert im.format=='PNG' and im.size in ([(1440,720),(720,1440)] if handoff and name=='controls-failure.png' else [(1440,720)])
            image=im.convert('RGB')
        if handoff and name=='live-before-save.png':
            sys.path.insert(0,str(ROOT/'stock-lab'))
            from layout_vision import white_disk
            try:value=white_disk(image,full_screen=True)
            except ValueError as err:value={'notMatched':str(err)}
            print('::notice title=Tested Unity stick::'+json.dumps(value),flush=True)
        for width in (512,432,352,288,224,160):
            thumb=image.copy();thumb.thumbnail((width,width//2 if image.width>image.height else width),Image.Resampling.LANCZOS);stream=io.BytesIO();thumb.save(stream,'JPEG',quality=55)
            jpeg=stream.getvalue()
            if len(jpeg)<=5750:break
        payload=base64.b64encode(jpeg).decode();assert len(payload)<=7800
        for at in range(0,len(payload),2700):
            meta={} if at else dict(pngSHA256=hashlib.sha256(data).hexdigest(),thumbnailSHA256=hashlib.sha256(jpeg).hexdigest())
            print('::notice title=Live layout '+name+'::'+json.dumps(dict(meta,offset=at,jpeg=payload[at:at+2700]),separators=(',',':')),flush=True)


def budget_titles(request):
    """Show two failed cold titles separately. Never mix their timings into an A/B/B/A."""
    import base64
    from PIL import Image, ImageStat
    takes=('A1','B1','B2','A2');stops=request['stops']
    assert request['profile']=='budget' and len(stops)==2 and stops[0]['attempt']<stops[1]['attempt']
    for stop in stops:
        assert stop.keys()=={'attempt','job','archive','digest','take'} and stop['take'] in takes
        row=dict(source=request['source'],run=request['run'],profile='budget',inspection='cold-title',**stop)
        data=verified_archive(row);take=stop['take']
        notes=json.loads(get(f"check-runs/{row['job']}/annotations?per_page=100"))
        failure,=[n['message'] for n in notes if n['title']=='Render budget benchmark' and n['annotation_level']=='failure']
        assert failure.endswith(f'No matched in-game screen: {take}-title.png; foreground app.buffer.n1989.grannylegacy.modded')
        prior=list(takes[:takes.index(take)])
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            assert take+'-title.png' not in z.namelist() and 'benchmark.json' not in z.namelist()
            assert all(k+'-meter.png' in z.namelist() and k+'-timestamps.json' in z.namelist() for k in prior)
            raw=member(z,'last-frame.png',4<<20)
        with Image.open(io.BytesIO(raw)) as im:
            assert im.format=='PNG' and im.size in ((1440,720),(720,1440))
            frame=im.convert('RGB')
        for width in (512,432,352,288,224,160,112):
            small=frame.copy();small.thumbnail((width,width),Image.Resampling.LANCZOS)
            out=io.BytesIO();small.save(out,'JPEG',quality=60,optimize=True);jpeg=out.getvalue()
            if len(jpeg)<=6700:break
        assert 0<len(jpeg)<=6700
        meta=dict(attempt=row['attempt'],take=take,prior=prior,job=row['job'],pngSHA256=hashlib.sha256(raw).hexdigest(),
                  size=frame.size,meanRGB=[round(v,2) for v in ImageStat.Stat(frame).mean],
                  bytes=len(jpeg),jpegSHA256=hashlib.sha256(jpeg).hexdigest())
        payload=base64.b64encode(jpeg).decode('ascii')
        for at in range(0,len(payload),3000):
            part=dict(meta if at==0 else {},offset=at,jpeg=payload[at:at+3000]);print('::notice title=Stopped cold title '+take+'::'+json.dumps(part,separators=(',',':')),flush=True)


def first_play_stop(z, row, *, after_export=False):
    """The independent cold B2 matched a title, but the first tap did not match Options.
    Compare the actual pre/post captures without brightening them or sending another tap.
    """
    from PIL import Image, ImageChops, ImageStat
    from play_menu import labels_match
    notes=json.loads(get(f"check-runs/{row['job']}/annotations?per_page=100"))
    if after_export:
        # Wallet-only signed game on the combined boot + settings trial. The
        # first two boot recordings are NOT the later post-export cold process.
        failure,=[n['message'] for n in notes if n['title']=='Settings file check' and n['annotation_level']=='failure']
        assert failure.endswith('No matched in-game screen: transfer-restored-options.png; foreground app.buffer.n1989.grannylegacy.modded')
        assert 'settings-check.json' not in z.namelist() and 'transfer-restored-options.png' not in z.namelist()
        report=json.loads(member(z,'boot-check.json',32<<10))
        assert (report['run'],report['source'])==(row['run'],row['source'])
        names=('current-title.png','settings-failure.png')
    else:
        failure,=[n['message'] for n in notes if n['title']=='Render budget benchmark' and n['annotation_level']=='failure']
        assert failure.endswith('No matched in-game screen: B2-options.png; foreground app.buffer.n1989.grannylegacy.modded')
        assert all(n not in z.namelist() for n in ('B2-options.png','B2-timestamps.json','benchmark.json'))
        assert all(k+'-timestamps.json' in z.namelist() for k in ('A1','B1'))
        names=('B2-title.png','last-frame.png')
    refs=ROOT/'checks/results/mobile-1.3.3/play-menu'
    def reference(name):
        with Image.open(refs/name) as im:return im.convert('L')
    title=reference('before-play.png');opts=reference('after-play-8s.png')
    title_boxes=((878,51,1248,225),(1103,238,1248,296),(258,348,426,432),(268,552,389,604))
    option_boxes=((1170,628,1393,687),(626,25,827,67));images=[];obs={}
    for name in names:
        raw=member(z,name,4<<20)
        with Image.open(io.BytesIO(raw)) as im:
            assert im.format=='PNG' and im.size==(1440,720);images.append(im.convert('L'))
        obs[name]=dict(sha256=hashlib.sha256(raw).hexdigest(),title=labels_match(raw,title,title_boxes),
                       options=labels_match(raw,opts,option_boxes))
    assert obs[names[0]]['title'] and not obs[names[1]]['options']
    obs['meanLumaDifference']=round(ImageStat.Stat(ImageChops.difference(*images).crop((0,0,1440,600))).mean[0],3)
    print('::notice title=First Play comparison::'+json.dumps(obs),flush=True)
    landscape_screen(z,names[1],'After first Play',max_bytes=21700)


def plain_stop(z):
    """Only named captures and bounded diagnostics from the plain device."""
    images=('old-owned.png','new-owned.png','partial-retained-purchase.png','last-frame.png')
    summary_row={'retainedCaptures':{n:hashlib.sha256(member(z,n,4<<20)).hexdigest() for n in images if n in z.namelist()}}
    for fname in ('retention-install-startup.json','retention-update-startup.json','retention-partial-shop-startup.json','unmatched-title-export.json'):
        if fname in z.namelist():summary_row[fname]=json.loads(member(z,fname,16<<10))
    print('::notice title=Stopped retention stage::'+json.dumps(summary_row,separators=(',',':')),flush=True)
    return summary_row


def main():
    from PIL import Image
    root = ROOT/'checks/results/working-player'
    row = json.loads((root/'frame-request.json').read_bytes())
    kind = row.get('inspection','last-frame')
    if kind == 'budget-titles':
        budget_titles(row);return
    with zipfile.ZipFile(io.BytesIO(verified_archive(row))) as z:
        if kind == 'populated-stats':
            from review_stats_update import review
            proof=review(z,member,ROOT,row);msg=json.dumps(proof,separators=(',',':'));assert len(msg)<3950
            print('::notice title=Populated Stats installer check::'+msg,flush=True)
            if row.get('includePlainStop'):plain_stop(z)
            landscape_screen(z,'stats-update/installer-handoff-title.png','Playable installer title',max_bytes=16300);return
        if kind in ('first-play-stop','post-export-play'):
            first_play_stop(z,row,after_export=kind=='post-export-play');return
        if kind == 'controls-board':
            sys.path.insert(0,str(ROOT/'mod-studio/publish'))
            from feature_evidence import observed
            report=json.loads(member(z,'better-controls.json',64<<10))
            assert (report['source'],report['run'],report['edition'])==(row['source'],row['run'],'26.22')
            observed('better-controls',report)
            landscape_screen(z,'live-drag-and-appearance.png','Installed controls editor');return
        if kind == 'library-screen':
            landscape_screen(z,'white-two-pane-browser.png','Installed mod library');return
        if kind == 'visuals-knobs':
            landscape_screen(z,'chosen-before.png','Initial Visuals sliders');return
        if kind in ('live-hud','save-handoff'):
            live_hud(z,handoff=kind=='save-handoff');return
        if kind == 'pause-slider':
            pause_slider(z);return
        if kind == 'hunt-cue':
            hunt_cue(z, row)
            return
        if kind == 'paired-models':
            selection=json.loads((root/'feature-review.json').read_bytes())
            for key,message in paired(z,selection,row).items():
                print('::notice title=Installed visual '+key+'::'+message,flush=True)
            return
        if kind == 'whole-body':
            proof = json.loads((root/'controls-and-startup/skin-swaps-and-blank.json').read_bytes())
            assert row['profile'] == 'skin' and proof['conclusion'] == 'failure'
            assert all(proof[k] == row[k] for k in ('run','job','source')) and (proof['artifact']['id'], proof['artifact']['digest']) == (row['archive'], row['digest'])
            for choice, item in overview(z, proof['wholeBody']).items():
                # Checks truncates one annotation at 4096 characters. Send at
                # most three notices per case (metadata + up to two pieces).
                import base64
                payload = item.pop('jpeg')
                item['thumbnailSHA256'] = hashlib.sha256(base64.b64decode(payload,validate=True)).hexdigest()
                item['encodedLength'] = len(payload)
                print('::notice title=Reviewed whole-body '+choice+'::'+json.dumps(item,separators=(',',':')),flush=True)
                for offset in range(0,len(payload),2700):
                    print(f'::notice title=Whole-body crop {choice}::{offset} '+payload[offset:offset+2700],flush=True)
            return
        if kind=='retention-stop':
            summary_row=plain_stop(z)
            if 'last-frame.png' not in summary_row['retainedCaptures']:return
        elif kind!='last-frame':raise ValueError('Unknown inspection')
        data = member(z,'last-frame.png',4 << 20)
    with Image.open(io.BytesIO(data)) as im:
        assert im.format == 'PNG' and im.size in ((1440,720),(720,1440)); im.verify()
    f = Path(os.environ['RUNNER_TEMP'])/'reviewed-last-frame.png'; f.write_bytes(data)
    sys.path.insert(0, str(ROOT/'mod-studio/publish'))
    from read_game_frame import summary
    summary(f, ROOT/'checks/results/mobile-1.3.3/play-menu/before-play.png')


if __name__ == '__main__':main()
