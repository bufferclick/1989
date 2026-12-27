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
from interaction import GAME, HERE, MENU, REFS, adb, capture, editor, foreground, install_stock, labels_match, sha256
from stock_surface import cold
from content_menus import PINS, OPTIONS as PLAY_OPTIONS, TITLE as PLAY_TITLE
from catalog_pages import PAGES, SPECS
from stick_pack import profile as read_profile
from layout_vision import green_at, green_marker, image, point, purple_choice, white_disk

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
    chooser_boxes = CHOOSER_BOXES
    stick_button = (832,221)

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
        if purple_choice(view) and labels_match(b,self.ref['chooser'],self.chooser_boxes):return 'chooser'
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

    def sensor_shake(self,hold=.14):
        initial=adb('emu','sensor','get','acceleration');m=SENSORS.search(initial)
        if not m or 'OK' not in initial:raise RuntimeError('No ordinary emulated accelerometer available')
        base=tuple(map(float,m.groups()))
        if not all(math.isfinite(v) and abs(v)<20 for v in base):raise ValueError('Unrecognized initial accelerometer state')
        def set_accel(values):
            s=adb('emu','sensor','set','acceleration',':'.join(f'{v:.5f}' for v in values))
            if 'OK' not in s:raise RuntimeError('Virtual accelerometer did not accept the motion')
        try:
            for delta in (24,-24,24,-24,24,-24):
                set_accel((base[0]+delta,base[1],base[2]));time.sleep(hold)
        finally:set_accel(base)
        self.events.append({'gesture':'physical-device shake via emulator accelerometer','baselineMps2':base,'xDeltaMps2':[24,-24]*3,'restoredSensor':True,'secondsPerPosition':hold})

    def exit_to_game(self):
        state,b=self.wait({'hud','pause','chooser'})
        if state=='chooser':
            self.tap((99,655),'Back from Controls Management');state,b=self.wait({'pause','hud'})
        if state=='pause':
            self.tap((945,493),'Resume');_,b=self.wait({'hud'})
        return b

    def open_room(self):
        # Do not assume that a transition finished 20s after Options. Observe title,
        # Options, Tips and the *actual bright HUD*, and only tap a stable named screen.
        # A single relaunch is allowed before measurement if the stock game went Home.
        ref={
            'title': (checked_gray(REFS/PLAY_TITLE,PINS[PLAY_TITLE]),((258,348,426,432),(268,552,389,604)),(340,390)),
            'options': (checked_gray(REFS/PLAY_OPTIONS,PINS[PLAY_OPTIONS]),((1170,628,1393,687),(626,25,827,67)),(1280,657)),
            'tips': (checked_gray(SPECS['tips'][0],json.loads((PAGES/'menus.json').read_text())['sha256']['continue-12s.png']),SPECS['tips'][1],SPECS['tips'][2])}
        for attempt in (1,2):
            cold();until=time.monotonic()+185;prev=None;observed=None;sent={};last_tap=0
            while time.monotonic()<until:
                b=self.frame();pkg=foreground();state='transition';now=time.monotonic()
                if b and pkg==GAME:
                    if labels_match(b,self.ref['hud'],HUD_BOXES):
                        try:white_disk(image(b))
                        except ValueError:pass
                        else:
                            self.events.append({'navigation':'gameplay HUD','attempt':attempt});return b
                    for key,(template,boxes,_) in ref.items():
                        if labels_match(b,template,boxes):state=key;break
                elif pkg:state='foreground: '+pkg
                if prev!=state:
                    prev=state;observed=now;self.events.append({'navigation':state,'attempt':attempt})
                    if b and state in ref:self.save('nav-'+state+'.png',b)
                steady=now-observed
                if state in ref and steady>=(4.0 if state=='title' else 1.1) and now-last_tap>5 and sent.get(state,0)<2:
                    self.tap(ref[state][2],state+': confirmed player navigation');sent[state]=sent.get(state,0)+1;last_tap=now
                if state.startswith('foreground: ') and 'launcher' in state and steady>12 and attempt==1:break
                time.sleep(.5)
            else:raise RuntimeError(f'Could not reach gameplay HUD; last observed {prev}, foreground {foreground()}')
        raise RuntimeError('Stock returned Home; no layout measurement')

    def open_editor(self):
        b,_=editor(self.out)
        if self.state(b)!='chooser':raise RuntimeError('Did not reach the purple control chooser')

    def profile(self,label,path,*,repeat_if_active=False):
        xy=point(path);self.open_editor()
        # On re-entry the green marker may start at its old position. Never
        # mistake a closed chooser or the old grey disk for the edit state.
        until=time.monotonic()+13;sent=0;last_sent=0;active=False
        while time.monotonic()<until:
            b=self.frame()
            if not b:continue
            view=image(b)
            if green_marker(view) is not None and not purple_choice(view):
                active=True;self.save(label+'-selected.png',b);break
            if self.state(b)=='chooser' and sent<2 and time.monotonic()-last_sent>3:
                self.tap(self.stick_button,'Select movement stick');sent+=1;last_sent=time.monotonic()
            time.sleep(.18)
        if not active:raise RuntimeError('No visibly active stick editor after matched selection')
        self.tap(xy,'Position the selected stick');self.preview(xy,label+'-preview.png');self.sensor_shake()
        time.sleep(.6);b=self.frame()
        if b:self.save(label+'-after-motion.png',b)
        # Slow AVDs can miss the brief acceleration change. Only repeat the
        # physical gesture if the selected marker is STILL at the requested
        # position. Never shake an unrelated screen or write a saved point.
        if repeat_if_active and b and self.state(b)=='other' and green_at(image(b),xy):
            time.sleep(1.5);b=self.frame()
            if b and self.state(b)=='other' and green_at(image(b),xy):
                self.sensor_shake(hold=.45)
        return self.exit_to_game()


def main(apk,out):
    info=install_stock(apk);out.mkdir(parents=True,exist_ok=False);probe=Probe(out);states=[]
    record={'experiment':'layout','run':int(os.environ['GITHUB_RUN_ID']),'source':os.environ['GITHUB_SHA'],'api':34,'game':info,
            'scope':'Two authored ROTO 1 packs read only by this test runner. Stock consumes ordinary touches and accelerometer input in its own Controls Management UI, not the .roto or JSON. Fresh emulator, no other helper installed.',
            'events':probe.events,'states':states}
    def measure(b,filename,profile=None):
        if probe.state(b)!='hud':raise ValueError('Not a resumed stock HUD frame')
        probe.save(filename,b);s={'foreground':foreground(),'frame':filename,**white_disk(image(b))}
        if s['foreground']!=GAME:raise RuntimeError('Game not in foreground')
        if profile:s.update(profile=profile.name,profileSha256=sha256(profile),requestedTap=list(point(profile)),decodedInput=read_profile(profile))
        states.append(s);return s['center']
    try:
        b=probe.open_room();original=measure(b,'01-original.png')
        names=json.loads((HERE/'experiment.json').read_text())['packs']
        if not isinstance(names,list) or len(names)!=2 or any(not isinstance(n,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,47}\.roto',n) for n in names) or names[0]==names[1]:raise ValueError('Expected two distinct local authored .roto inputs')
        a,b=(HERE/'packs'/n for n in names)
        if math.dist(point(a),point(b))<80:raise ValueError('Profiles too close for a distinctive two-input test')
        first=measure(probe.profile('a',a),'02-profile-a.png',a)
        if math.dist(first,original)<55:raise RuntimeError('First profile did not visibly displace the resumed gameplay stick')
        # Start a new game process, not a new installation. Separate the two
        # physical shake gestures and independently observe whether A survived.
        relaunched=measure(probe.open_room(),'cold-between.png')
        record['afterColdLaunch']={'center':relaunched,'matchesA':math.dist(relaunched,first)<=8,'matchesOriginal':math.dist(relaunched,original)<=8}
        second=measure(probe.profile('b',b),'03-profile-b.png',b)
        if min(math.dist(second,original),math.dist(second,first))<55:raise RuntimeError('Second profile not distinguishable on resumed HUD')
        expected=[q-p for p,q in zip(point(a),point(b))];actual=[q-p for p,q in zip(first,second)]
        if math.dist(actual,expected)>12:raise RuntimeError('Observed displacement did not follow the authored point displacement')
        record['profileDelta']={'requested':expected,'measured':actual}
        probe.open_editor();probe.tap((959,130),'Reset controls on this fresh disposable installation')
        time.sleep(.6);restored=measure(probe.exit_to_game(),'04-restored.png')
        if math.dist(restored,original)>8:raise RuntimeError('Reset did not restore initial HUD location')
        record['result']='two distinct visible stick positions and reset on resumed stock HUD'
        record['sha256']={p.name:sha256(p) for p in sorted(out.glob('*.png'))};(out/'record.json').write_text(json.dumps(record,indent=2)+'\n')
    except Exception as exc:
        b=probe.frame() or probe.last
        if b:probe.save('last-stock.png',b)
        record['lastForeground']=foreground();record['incomplete']=str(exc);(out/'diagnostic.json').write_text(json.dumps(record,indent=2)+'\n');raise

if __name__=='__main__':
    try:main(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception:
        print('::error title=Stock layout experiment::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-2300:].replace('%','%25'),flush=True);raise
