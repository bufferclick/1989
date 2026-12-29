"""Observe an ordinary Granny-enabled run. No synthetic pursuit, forced AudioSource,
AI edits, microphone or saved recording. An uneventful trial is not playback proof.
"""
import json
import os
import re
import sys
import traceback
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ('mod-studio/ci', 'spawn-build', 'world-settings', 'optimization-lab')]
import device_studio as r
from day_one import start_from_options
from hunt_result import BLOCKS, CASES, verify_trials
from import_test import choose
from local_game import title
from music_readback import clips, source_pitches, tone, verify
from review_caption import match as match_room
from settings_controls import game_control
from tone_monitor import TONES, classify, measure_output


def run():
    assert os.environ.get('RUNNER_ENVIRONMENT') == 'github-hosted'
    assert r.M == 'app.buffer.n1989.player.rehearsal' and r.shell('getprop', 'ro.kernel.qemu') == '1'
    p = r.COPY
    r.install_stock(r.APK)
    assert 'Success' in r.adb('install', r.MANAGER)
    r.home()
    for n, name in enumerate(('Custom-Music.roto', 'Granny-Spawn-Selector.roto'), 1):
        r.ui.push(ROOT / 'mods' / name, name)
        r.add(name)
        r.own(r.count(n))
    r.shell('cmd', 'media_session', 'volume', '--stream', '3', '--set', '10')
    baseline = clips(r.APK)
    pitches = source_pitches(r.APK)
    wav = r.D / 'hunt-trial.wav'
    chosen = {'chase': (24000, 1, tone(wav, 24000, 1, TONES['chase']))}
    r.ui.push(wav, wav.name)
    intro = r.intro_tools()
    with Image.open(intro.HUD) as image:
        hud = image.convert('L')
    trials = {}
    receipt = {'source': os.environ['GITHUB_SHA'], 'run': int(os.environ['GITHUB_RUN_ID']),
               'game': p, 'pitches': pitches, 'trials': trials}

    def save():
        (r.OUT / 'hunt-output.json').write_text(json.dumps(receipt, indent=2) + '\n')

    def sign(op, custom):
        r.ui.tap(r.tap_sign(2, op))
        r.opened_game(p)
        title(p)
        file = r.installed_copy(p)
        info = r.identity(file)
        assert info['package'] == p and info['launcher'] == r.STATS_ACTIVITY
        signer, = info['signerSha256']
        assert signer != r.CERT
        # ONLY regular hunt variants may point at the test WAV. In particular,
        # title, ambience, ordinary score and spider must all remain stock.
        verify(r.APK, file, baseline, chosen if custom else {}, False)
        return {'apk': info['sha256'], 'signer': signer, 'customChase': custom}

    def restart():
        r.base.start(p, r.STATS_ACTIVITY)
        title(p)

    def set_chase(on):
        restart()
        intro.tap(p, 340, 490)
        control = lambda label, **want: game_control(r, p, label, **want)
        for label in ('Custom Music  ·  1.0', 'Settings', 'Tracks and spider chase'):
            r.ui.tap(control(label))
        if on:
            r.ui.tap(control('Choose chase track'))
            r.ui.file_row(wav.name, return_to=p)
        else:
            r.ui.tap(control('Chase', checked='true'))
        control('Chase', checked=str(on).lower())
        r.ui.tap(control('Back'));r.ui.tap(control('Back'))
        r.ui.tap(control('Close'))
        title(p)
        r.home()

    def observe(name, install):
        installed = r.shell('pm', 'path', p).removeprefix('package:')
        assert installed.startswith('/data/app/') and r.shell('sha256sum', installed).split()[0] == install['apk']
        pid = r.shell('pidof', p)
        assert re.fullmatch(r'\d+', pid)
        label = 'hunt-' + name
        # The normal selector changes the starting room, not Granny's vision or
        # state. Verify the actual Bedroom caption rather than assume a tap landed.
        knob = choose(intro, 2, label)
        with Image.open(r.OUT / (label + '-caption.png')) as caption:
            overlap = match_room(caption, 3)
        options = start_from_options(r, p, intro, label, granny=CASES[name])
        result = dict(install, pid=int(pid), captionIoU=overlap, handleX=knob, options=options, blocks=[])
        # A HUD already appears during wake-up. Verify that the normal controls
        # respond before starting the mixer observation. Do not touch AI or clocks.
        intro.tap(p,63,60);intro.frame(p,label+'-ready-pause',intro.PAUSE,intro.OPTIONS)
        intro.tap(p,945,493);intro.frame(p,label+'-ready-hud',intro.HUD,intro.STICK)
        trials[name] = result
        save()

        def frame():
            raw = r.base.snap(p)
            assert raw and r.shell('pidof', p) == pid, 'Not the same foreground game'
            return raw, bool(r.base.labels_match(raw, hud, intro.STICK))

        for i in range(BLOCKS):
            before, before_hud = frame()
            middle = []
            def navigate():
                raw,live=frame();middle.append((raw,live))
                if not live or r.base.foreground()!=p:return
                # Try the right-hand doorway instead of walking into the rear wall
                # between recordings. All four cases use the same route and timing.
                # Only tap the Interact control on a matched game HUD.
                if i in (2,5,8):intro.tap(p,1281,243)
                if i in (1,6):r.shell('input','swipe','840','309','1010','309','260')
                dx,dy=((42,-43),(25,-55),(0,-58),(-18,-55))[i%4]
                r.shell('input','swipe','209','522',str(209+dx),str(522+dy),'1100')
            counts = measure_output(lambda pcm: classify(pcm, pitches), navigate)
            after, after_hud = frame()
            during, during_hud = middle[0]
            block = dict(beforeHUD=before_hud, duringHUD=during_hud, afterHUD=after_hud,
                         windows=counts['windows'], audible=counts['audible'], chase=counts['longest']['chase'])
            result['blocks'].append(block)
            if block['chase'] >= 5 and not (r.OUT / (label + '-cue.png')).exists():
                for suffix, image in (('-before-cue', before), ('-cue', during), ('-after-cue', after)):
                    (r.OUT / (label + suffix + '.png')).write_bytes(image)
            save()
        print('::notice title=Hunt trial::' + json.dumps({'case': name, 'options': options, 'room': overlap,
              'longest': [b['chase'] for b in result['blocks']], 'audible': [b['audible'] for b in result['blocks']]}), flush=True)

    observe('stock', sign('Install', False))
    set_chase(True)
    custom = sign('Update', True)
    observe('customAlone', custom)
    restart()
    observe('customOpponent', custom)
    set_chase(False)
    observe('restored', sign('Update', False))
    verify_trials(trials)
    print('::notice title=Hunt output::Selected regular hunt signature on the matched Granny-enabled HUD; absent with Granny off on the same APK and in the two stock-clip controls. No spider or physical speaker claim.', flush=True)


if __name__ == '__main__':
    try:
        run()
    except Exception:
        print('::error title=Hunt observation::' + ' | '.join(traceback.format_exc(limit=6).splitlines())[-2000:], flush=True)
        raise
