"""Apply two authored *touch profiles* through the stock game's own tap + shake UI.
The runner reads the JSON, not Granny. Measure unedited, resumed gameplay frames and reset.
"""
import json
import math
import os
from pathlib import Path
import re
import sys
import time
import traceback
from PIL import Image
from interaction import GAME, HERE, MENU, REFS, adb, capture, editor, foreground, install_stock, labels_match, room, sha256
from layout_vision import green_at, image, point, purple_choice, white_disk

REVIEW = REFS.parent/'held-controls'
OPTIONS = REFS.parent/'file-desk/gear-6-ui.png'
SENSORS = re.compile(r'acceleration\s*=\s*(-?[\d.]+)\s*:\s*(-?[\d.]+)\s*:\s*(-?[\d.]+)')
HUD_BOXES = ((32,32,94,92),(136,96,194,228))
CHOOSER_BOXES = ((563,126,883,166),(30,625,170,681))
PAUSE_BOXES = ((644,51,804,100),(884,470,1011,514))


def checked_gray(path, digest):
    if sha256(path)!=digest:raise ValueError('Reference image digest mismatch')
    with Image.open(path) as im:return im.convert('L')


def references():
    return {'hud':checked_gray(REVIEW/'real-hud.png','f086e7c03f0bf3871a65e41daad60160ce24fab51882580888e0654619a27d53'),
            'chooser':checked_gray(MENU,'772fab21de3b31cb79142c1e9579c62237dd5f03ee2d6a0e431cb8adf0aef3fd'),
            'pause':checked_gray(OPTIONS,json.loads((OPTIONS.parent/'follow-up.json').read_text())['sha256'][OPTIONS.name])}


class Probe:
    def __init__(self, out):
        self.out=out;self.ref=references();self.events=[];self.last=None

    def save(self,name,b):
        (self.out/name).write_bytes(b)

    def frame(self):
        b=capture()
        if b and foreground()==GAME:self.last=b;return b
        return None

    def state(self,b):
        view=image(b)
        if purple_choice(view) and labels_match(b,self.ref['chooser'],CHOOSER_BOXES):return 'chooser'
        if labels_match(b,self.ref['pause'],PAUSE_BOXES):return 'pause'
        if labels_match(b,self.ref['hud'],HUD_BOXES):return 'hud'
        return 'other'

    def wait(self, choices, timeout=18):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            b=self.frame()
            if b:
                state=self.state(b)
                if state in choices:return state,b
            time.sleep(.3)
        raise RuntimeError('Did not see expected screen: '+', '.join(sorted(choices)))

    def tap(self,p,description):
        if foreground()!=GAME:raise RuntimeError('Game not in foreground; tap withheld')
        adb('shell','input','tap',str(p[0]),str(p[1]));self.events.append({'tap':list(p),'control':description})

    def preview(self,p,name):
        until=time.monotonic()+8
        while time.monotonic()<until:
            b=self.frame()
            if b and green_at(image(b),p):self.save(name,b);return
            time.sleep(.25)
        raise RuntimeError('No bright green placement preview at '+str(p))

    def sensor_shake(self):
        initial=adb('emu','sensor','get','acceleration');m=SENSORS.search(initial)
        if not m or 'OK' not in initial:raise RuntimeError('No ordinary emulated accelerometer available')
        base=tuple(map(float,m.groups()))
        if not all(math.isfinite(v) and abs(v)<20 for v in base):raise ValueError('Unrecognized initial accelerometer state')
        def set_accel(values):
            s=adb('emu','sensor','set','acceleration',':'.join(f'{v:.5f}' for v in values))
            if 'OK' not in s:raise RuntimeError('Virtual accelerometer did not accept the motion')
        try:
            for delta in (24,-24,24,-24,24,-24):
                set_accel((base[0]+delta,base[1],base[2]));time.sleep(.14)
        finally:set_accel(base)
        self.events.append({'gesture':'physical-device shake via emulator accelerometer','baselineMps2':base,'xDeltaMps2':[24,-24]*3,'restoredSensor':True})

    def exit_to_game(self):
        state,b=self.wait({'hud','pause','chooser'})
        if state=='chooser':
            self.tap((99,655),'Back from Controls Management');state,b=self.wait({'pause','hud'})
        if state=='pause':
            self.tap((945,493),'Resume');_,b=self.wait({'hud'})
        return b

    def open_editor(self):
        b,_=editor(self.out)
        if self.state(b)!='chooser':raise RuntimeError('Did not reach the purple control chooser')

    def profile(self,label,path):
        xy=point(path);self.open_editor();self.tap((832,221),'Select movement stick')
        self.preview((832,221),label+'-selected.png');self.tap(xy,'Position the selected stick')
        self.preview(xy,label+'-preview.png');self.sensor_shake()
        time.sleep(.6);b=self.frame()
        if b:self.save(label+'-after-motion.png',b)
        return self.exit_to_game()


def main(apk,out):
    info=install_stock(apk);out.mkdir(parents=True,exist_ok=False);probe=Probe(out);states=[]
    record={'experiment':'layout','run':int(os.environ['GITHUB_RUN_ID']),'source':os.environ['GITHUB_SHA'],'api':34,'game':info,
            'scope':'Two local lab profiles read only by this test runner. Stock consumes ordinary touches and accelerometer input in its own Controls Management UI, not the JSON. Fresh emulator, no other helper installed.',
            'events':probe.events,'states':states}
    def measure(b,filename,profile=None):
        if probe.state(b)!='hud':raise ValueError('Not a resumed stock HUD frame')
        probe.save(filename,b);s={'foreground':foreground(),'frame':filename,**white_disk(image(b))}
        if s['foreground']!=GAME:raise RuntimeError('Game not in foreground')
        if profile:s.update(profile=profile.name,profileSha256=sha256(profile),requestedTap=list(point(profile)))
        states.append(s);return s['center']
    try:
        b,_=room(out);original=measure(b,'01-original.png')
        a=HERE/'profiles/left-middle.json';b=HERE/'profiles/low-middle.json'
        first=measure(probe.profile('a',a),'02-profile-a.png',a)
        if math.dist(first,original)<55:raise RuntimeError('First profile did not visibly displace the resumed gameplay stick')
        second=measure(probe.profile('b',b),'03-profile-b.png',b)
        if min(math.dist(second,original),math.dist(second,first))<55:raise RuntimeError('Second profile not distinguishable on resumed HUD')
        probe.open_editor();probe.tap((959,130),'Reset controls on this fresh disposable installation')
        time.sleep(.6);restored=measure(probe.exit_to_game(),'04-restored.png')
        if math.dist(restored,original)>8:raise RuntimeError('Reset did not restore initial HUD location')
        record['result']='two distinct visible stick positions and reset on resumed stock HUD'
        record['sha256']={p.name:sha256(p) for p in sorted(out.glob('*.png'))};(out/'record.json').write_text(json.dumps(record,indent=2)+'\n')
    except Exception as exc:
        b=probe.frame() or probe.last
        if b:probe.save('last-stock.png',b)
        record['incomplete']=str(exc);(out/'diagnostic.json').write_text(json.dumps(record,indent=2)+'\n');raise

if __name__=='__main__':
    try:main(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception:
        print('::error title=Stock layout experiment::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-2300:].replace('%','%25'),flush=True);raise
