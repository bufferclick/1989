"""Installed Mod Menu → Files → sign → real Unity AudioClip readback.
Only fixture tones, no stock or user audio leaves the test device/runner.
"""
import json, os, re, subprocess, sys, traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'mod-studio/ci'), str(ROOT/'world-settings'), str(ROOT/'optimization-lab')]
import device_studio as r
from local_game import title,shop
from music_readback import clips, source_pitches, tone, verify
from settings_controls import game_control
from day_one import start_from_options


def run(*,playback=False):
    manager,p=r.M,r.COPY;assert manager.endswith('.rehearsal');r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home()
    for k in ['Custom-Music','Unlock-All']:
        f=r.OUT/(k+'.roto');r.ui.push(f,f.name);r.add(f.name)
    def sign(op):r.ui.tap(r.tap_sign(2,op));r.opened_game(p);title(p)
    def node(text,app=p):return r.ui.wait(lambda n:n.get('package')==app and text in (n.get('text'),n.get('content-desc')),timeout=25)
    def click(text,app=p):r.ui.tap(node(text,app))
    def open_mod(label):r.shell('input','tap','340','490');click(label+'  ·  1.0');click('Settings')
    def music():open_mod('Custom Music');click('Tracks and spider chase');node('Custom Music')
    def control(text, **wanted):return game_control(r,p,text,**wanted)
    def back_from_music():click('Back');click('Back');click('Close');title(p)
    from imageio_ffmpeg import get_ffmpeg_exe
    chosen={};files={};lossy={'title','chase'}
    for k,rate,ch,hz in [('title',32000,2,680),('background',44100,1,330),('chase',24000,2,990)]:
        # An identifiable stereo title stays present throughout the button test.
        # The left channel carries the foreground melody and the right has a
        # quieter, independent part. Both must round-trip in the installed MP3.
        gains=(2.,.25) if k=='title' else None
        f=r.D/(k+'.wav');chosen[k]=(rate,ch,tone(f,rate,ch,hz,gains));encoded=f.with_suffix({'title':'.mp3','chase':'.m4a','background':'.flac'}[k]);subprocess.run([get_ffmpeg_exe(),'-loglevel','error','-i',str(f),'-y',str(encoded)],check=True);files[k]=encoded.name;r.ui.push(encoded,encoded.name)
    # No extension or provider MIME hint: Files must still offer this genuine MP3.
    disguised='my-song.bin';r.ui.push(r.D/files['title'],disguised);files['title']=disguised
    bad=r.D/'not-a-song.bin';bad.write_bytes(b'Not audio.');r.ui.push(bad,bad.name)
    assert r.shell('getprop','ro.kernel.qemu')=='1'  # never operate the media volume of a phone
    measured={};level=None
    if playback:
        pitches=source_pitches(r.APK)
        print('::notice title=Stock playback pitches::'+json.dumps(pitches),flush=True)
    def listen(label):
        if playback:
            from tone_monitor import capture, fixture_volume
            assert r.base.foreground()==p
            # Preserve independent installed-clip / restore results even if the
            # runner lacks a functioning audio backend. Fail playback at the end.
            try:
                assert fixture_volume(r)==level,'AVD volume changed between stock and updated game'
                measured[label]=capture(pitches)
            except (OSError,subprocess.SubprocessError,RuntimeError,AssertionError) as error:measured[label]={'unavailable':str(error)}
            assert r.base.foreground()==p
            print('::notice title=Emulator output spectrum::'+label+' '+json.dumps(measured[label]),flush=True)
            if not measured[label].get('audible'):
                pid=r.shell('pidof',p);assert re.fullmatch(r'\d+',pid)
                players=[s for s in r.shell('dumpsys','audio').splitlines() if re.search(r'/'+pid+r'\b',s) and 'state:' in s]
                states=sorted(set(m[1] for s in players if (m:=re.search(r'\bstate:\s*([a-zA-Z]+)',s))))
                print('::notice title=Guest audio diagnostics::'+json.dumps(dict(stage=label,players=states,
                      volume=r.shell('cmd','media_session','volume','--stream','3','--get')[-240:],silent=r.shell('getprop','ro.audio.silent'))),flush=True)
    def bedroom(label):
        # The normal background source is separate from room ambience and chase.
        # Use actual game checkboxes, not prefs or forced playback on a test source.
        intro=r.intro_tools();intro.tap(p,340,390)
        start_from_options(r,p,intro,label,granny=False)
        listen(label);intro.frame(p,label+'-after',intro.HUD,intro.STICK)

    def check_bedroom(label):
        try:bedroom(label)
        except (AssertionError,ValueError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
            measured[label]={'unavailable':str(exc)}
            print('::notice title=Bedroom output unavailable::'+label+': '+str(exc)[:400],flush=True)
            # Keep the installed clip and independent restore checks. A missing
            # gameplay measurement still fails the output assertion below.

    sign('Install');base=clips(r.APK)
    if playback:
        from tone_monitor import fixture_volume
        level=fixture_volume(r)
    listen('originalTitle')
    if playback:
        check_bedroom('originalBedroom');r.base.start(p,r.STATS_ACTIVITY);title(p)
    open_mod('Unlock All');click('Coin-shop purchases');click('Unlock missing items');node('Unlocked 50 missing items. Reopen the Shop or Inventory to see them.')
    click('Coin-shop purchases');click('Unlock missing items');node('Unlocked 12 missing items. Reopen the Shop or Inventory to see them.');click('Unlock missing items');node('Already owned. Nothing changed.');click('Back');click('Close');shop(p,'all-owned-zero-coins',0,unlocked=True)
    print('::notice title=Local unlock readback::Mod Menu added 50 missing colours, then 12 missing local purchases. Repeat added none. Shop showed the Grandpa prerequisite unlocked and still zero coins.',flush=True)
    music()
    for k in chosen:
        r.ui.tap(control('Choose '+k+' track'));r.ui.file_row(files[k],return_to=p)
        control({'title':'Title menu','background':'Ordinary gameplay','chase':'Chase'}[k],checked='true')
    # File label and per-game status are independently visible, not guessed from Files success.
    for k in chosen:control(files[k]+' · 0:02')
    control('Needs game update · In this game: Original')
    auditions={}
    def record_trial(which,counts):
        # A truncated window or missing Stop must leave a diagnostic, never a
        # feature receipt. Only numbers, no media or selected documents.
        auditions[which]=counts
        (r.OUT/'audition-check.json').write_text(json.dumps(auditions,indent=2)+'\n')
    if playback:
        from tone_monitor import classify,TAP_LEAD_IN,RATE
        from audition_output import reference,match,original_window,audition_pcm
        original,offset=reference(r.APK)
        def audition(which):
            button=control('Preview '+which+' title')
            pcm=audition_pcm(lambda:r.ui.tap(button));cut=2*round(RATE*TAP_LEAD_IN);pitches=dict.fromkeys(chosen,1.)
            pre=classify(pcm[:cut],pitches);stock=match(pcm,original)
            row=classify(pcm[cut:],pitches,compare_title=True)|{'stock':stock,'before':pre['longest'],'samples':len(pcm)//2}
            record_trial(which,row)
            if which=='original':
                start,part=original_window(pcm,stock['atMs'],offset)
            else:start,part=round(TAP_LEAD_IN*1000),pcm[cut:]
            record_trial(which,row|{'fromMs':start,'playing':classify(part,pitches)})
            print('::notice title=Audition output::'+which+' '+json.dumps(auditions[which]),flush=True)
    # Attempt both replacements on a slot that already contains a valid song.
    # The later installed FMOD/title-output comparison proves the same song survived.
    r.ui.tap(control('Choose title track'));r.ui.wait(r.ui.files);r.shell('input','keyevent','KEYCODE_BACK');node('Cancelled. Kept: '+disguised);control('Title menu',checked='true')
    r.ui.tap(control('Choose title track'));r.ui.file_row(bad.name,return_to=p);node('Could not use that file. Kept: '+disguised);control('Title menu',checked='true')
    spider='Use the chase selection for spider encounters';r.ui.tap(control(spider));control(spider,checked='true')
    click('Back');click('Back');click('Application status');control('Needs game update · Music: title, Music: background, Music: chase, Music: spider. Apply together with one game Update.');click('Review update in 1989');r.own(r.count(2));sign('Update');verify(r.APK,r.installed_copy(p),base,chosen,True,lossy)
    print('::notice title=Installed music readback::Title, ordinary gameplay, normal/alternate Granny hunt clips and opted-in spider hunt resolved to the selected PCM through FMOD. The MP3 with a generic extension survived picker cancellation and an undecodable replacement; FLAC and M4A were read through Files too. All unrelated clips and original sample data matched stock.',flush=True)
    listen('customTitle')
    if playback:
        from click_monitor import observe as observe_clicks, passed as clicks_passed
        try:clicks=observe_clicks(r,p,base[0],title,pitches,level)
        except (ValueError,RuntimeError,AssertionError,OSError,subprocess.SubprocessError) as exc:
            clicks={'unavailable':str(exc)};r.base.start(p,r.STATS_ACTIVITY);title(p)
        (r.OUT/'title-cue-output.json').write_text(json.dumps(clicks,indent=2)+'\n')
        check_bedroom('customBedroom');r.base.start(p,r.STATS_ACTIVITY);title(p)
    # A cold restart/update is not evidence of ownership by itself. Check the visible
    # Shop and ask the missing-only action about both groups again in the new process.
    open_mod('Unlock All');click('Unlock missing items');node('Already owned. Nothing changed.');click('Back');click('Close');shop(p,'cold-unlock',0,unlocked=True)
    print('::notice title=Cold local ownership::Both local groups already owned after update. Grandpa prerequisite still unlocked in the game shop at zero coins.',flush=True)
    if playback:listen('beforeCompareTitle')  # active title on this installation BEFORE opening the quiet page
    music();control('Active in this game: '+disguised+' · 0:02')
    if playback:
        # Three independently identifiable sounds on the SAME installation and
        # slot: A = the live title loop, B = a different draft, C = the stock score.
        # Neither preview can pass merely by leaving the Unity title audible.
        def replace_title(name):
            r.ui.tap(control('Choose title track'));r.ui.file_row(name,return_to=p);control(name+' · 0:02')
        replace_title(files['background']);control('Needs game update · In this game: '+disguised+' · 0:02')
        audition('selected');a=auditions['selected'];assert a['before']['title']==0 and a['before']['background']==0 and a['mixedWindows']==0 and a['longest']['title']==0 and a['longest']['background']>=5 and a['stock']['peak']<.35,a
        audition('original');b=auditions['original'];assert b['playing']['windows']==20 and b['playing']['longest']['title']==0 and b['playing']['longest']['background']==0 and b['before']['title']==b['before']['background']==0 and b['fromMs']>=1200 and b['longest']['title']==0 and b['longest']['background']==0 and b['stock']['peak']>=.65 and b['stock']['beforeTap']<.35 and b['stock']['atMs']>=1200,b
        r.ui.tap(control('Stop'));silent=audition_pcm(None);post=classify(silent,dict.fromkeys(chosen,1.));stopped=match(silent,original)
        tail=classify(silent[-4*RATE:],dict.fromkeys(chosen,1.));record_trial('stop',dict(tail=tail,longest=post['longest'],stock=stopped))
        assert max(post['longest'].values())==0 and tail['windows']==20 and tail['audible']==0 and stopped['peak']<.35,(post,tail,stopped)
        back_from_music();listen('afterCompareTitle');music()
        auditions['titleAroundPage']=[measured[k]['longest']['title'] for k in ('beforeCompareTitle','afterCompareTitle')]
        assert min(auditions['titleAroundPage'])>=5;record_trial('stopStockPeak',stopped['peak'])
        replace_title(disguised);control('Active in this game: '+disguised+' · 0:02')
    r.ui.tap(control('Ordinary gameplay'));control('Ordinary gameplay',checked='false');r.ui.tap(control(spider));control(spider,checked='false');back_from_music();r.home();sign('Update');verify(r.APK,r.installed_copy(p),base,{k:v for k,v in chosen.items() if k!='background'},False,lossy)
    print('::notice title=Independent restore::Turning off ordinary gameplay and spider coverage restored their stock clip metadata and audio while leaving title and regular chase custom.',flush=True)

    if playback:
        listen('retainedTitle');check_bedroom('restoredBedroom')
        (r.OUT/'music-output.json').write_text(json.dumps(measured,indent=2)+'\n')
        assert all('longest' in stats and stats['audible']>=5 for stats in measured.values()),measured
        def heard(label,key):return measured[label]['longest'][key]>=5  # ≥0.5 s continuously
        assert not heard('originalTitle','title') and heard('customTitle','title') and heard('retainedTitle','title'),measured
        assert not heard('originalBedroom','background') and heard('customBedroom','background') and not heard('restoredBedroom','background'),measured
        assert all(not heard(label,'background' if label.endswith('Title') else 'title') for label in measured),measured
        print('::notice title=Game output readback::Heard the two-note fixture signature at the title and in the ordinary Day 1 bedroom, then only at title after disabling background. No pursuit or physical speaker claim.',flush=True)
        assert clicks_passed(clicks),('Stock button sound not established at all three controls',clicks)
        result=dict(installedAndPendingLabels=True,auditions=auditions,selected=dict(title='MP3 in .bin',background='FLAC',chase='AAC in M4A'),cancelAndBadKeptTitle=True,spiderClipRestored=True,allClicksMatched=True,clicks=clicks,clickChannel='stereo downmix',mediaLevel=level,audible={k:measured[k]['longest'][t] for k,t in (('customTitle','title'),('retainedTitle','title'),('customBedroom','background'))},edition=r.EDITION,source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID']))
        (r.OUT/'tested-feature.json').write_text(json.dumps(result,indent=2)+'\n')
        print('::notice title=Title click output::Matched the stock click in Play, Mod Menu and its Close action; absent in the untapped control.',flush=True)

if __name__=='__main__':
    try:run(playback='--playback' in sys.argv[1:])
    except Exception:
        print('::error title=Music and inventory::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-2100:],flush=True);r.screen('tracks-failure.png');raise
