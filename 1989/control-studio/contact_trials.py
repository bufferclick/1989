"""Behavioural, foreground-only touch measurements in the locally signed game.
No game log or host-computed 'handled' counter stands in for the actual camera,
posture button, moving scene and stick. Only the last disposable rehearsal edits
its own saved stick through stock Controls Positioning; it never writes PlayerPrefs.
"""
import io,json,math,os,re,sys,traceback
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'mod-studio/ci'),str(ROOT/'local-game'),str(ROOT/'stock-lab')]
import device_studio as r
from local_game import title,leave_for_cold
from held_gesture import start_room,install_probe,room_transform,room_scale,horizontal_look,posture_mask,crouched,live_references
from layout_vision import white_disk


def run(*, reviewed=False):
    p=r.COPY;intro=r.intro_tools();probe='app.buffer.n1989.inputcheck'
    assert (r.M=='app.buffer.n1989.player' if reviewed else r.M.endswith('.rehearsal')) and r.shell('getprop','ro.kernel.qemu')=='1'
    r.shell('setprop','log.tag.RotoControls','DEBUG')
    r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home();install_probe(reviewed=reviewed)
    buttons='No-Annoying-Controls';stick='Dynamic-Joystick'
    def add(pack):
        f=r.OUT/(pack+'.roto');r.ui.push(f,f.name);r.add(f.name)
    def toggle(pack,on):
        r.click(pack.replace('-',' ')+', By bufferclick, '+('Off' if on else 'In use'));r.click('Turn '+('on' if on else 'off'))
    def sign(n,action):
        r.ui.tap(r.tap_sign(n,action));r.opened_game(p);title(p);return r.identity(r.installed_copy(p))['sha256']
    read_ms={}
    def take(mode,names,tag,args=()):
        assert r.base.foreground()==p;pid=r.shell('pidof',p);assert re.fullmatch(r'\d+',pid)
        out=r.adb('shell','am','instrument','-w','-e','contacts',mode,*args,probe+'/.HeldGesture',timeout=130);assert 'INSTRUMENTATION_CODE: -1' in out,out
        assert r.base.foreground()==p and r.shell('pidof',p)==pid
        if mode in ('left','right'):
            elapsed={k:int(ms) for k,ms in re.findall(r'INSTRUMENTATION_RESULT: (\w+ReadMs)=(\d+)',out)}
            assert set(elapsed)=={mode+'DownReadMs','beforeCancelReadMs'} and all(0<=ms<=2400 for ms in elapsed.values()),out
            read_ms[tag]=elapsed
        result={}
        for name in names:
            data=r.ui.adb('exec-out','run-as',probe,'cat','files/'+name+'.png');(r.OUT/f'touch-{tag}-{name}.png').write_bytes(data)
            with Image.open(io.BytesIO(data)) as f:assert f.size==(1440,720);result[name]=f.convert('RGB')
        return result
    def button_test(tag):
        ref=live_references(r,p,intro);area=str(posture_mask(ref['soloCrouch']).histogram()[-1])
        looks={k:[k+str(i) for i in range(1,7)] for k in ('look','emptyLook','ownerLook','afterLift')}
        f=take('button',['rest','still','pressed','dragged','up','second',*looks['look'],'emptyDown',*looks['emptyLook'],'lookHeld','otherMoved',*looks['ownerLook'],'ownerAlone',*looks['afterLift']],tag,('-e','crouched',area))
        def pan(a,b):
            transform,_=room_transform(f[a],f[b]);q=transform@[720,360,1];return round(math.dist(q,(720,360)),3)
        traces={k:horizontal_look([f[n] for n in [start,*looks[k]]]) for k,start in [('look','second'),('emptyLook','emptyDown'),('ownerLook','otherMoved'),('afterLift','ownerAlone')]}
        intrusion=pan('lookHeld','otherMoved');assert intrusion<2.5 and traces['ownerLook']['dx']*traces['afterLift']['dx']<0
        obs=dict(nonOwnerPan=intrusion,drag=pan('pressed','dragged'),secondLook=traces['look']['pixels'],emptyLook=traces['emptyLook']['pixels'],lookTracks=traces,idle=pan('rest','still'),postureChanged=crouched(posture_mask(f['up']),posture_mask(f['rest'])))
        print('::notice title=Button and independent look '+tag+'::'+json.dumps(obs),flush=True);assert obs['idle']<2.5;return obs
    def stick_test(zone,tag):
        from ring_readback import observe as ring_readback
        cases=('normal','left','right');f=take(zone,['rest','still','beforeCancel','cancelled',*[n+s for n in cases for s in ('Down','','Held','Up')]],tag)
        points={k:white_disk(v,full_screen=True)['center'] for k,v in f.items()};origin=points['still'];assert math.dist(origin,(210,522))<8
        expected={'left':(492,570),'right':(1010,536),'normal':origin};down={k:points[k+'Down'] for k in cases};assert all(math.dist(down[k],expected[k] if k==zone else origin)<8 for k in cases),down
        assert math.dist(points['beforeCancel'],expected[zone])<8 and math.dist(points['cancelled'],origin)<6
        dy={k:points[k+'Held'][1]-down[k][1] for k in cases};factor,_=room_scale(f[zone],f[zone+'Held']);idle,_=room_scale(f['rest'],f['still'])
        other='right' if zone=='left' else 'left';assert math.dist(points[other+'Held'],origin)<6 and abs(points[zone+'Held'][0]-expected[zone][0])<8
        obs=dict(zone=zone,down=down,stationaryDownReadMs=read_ms[tag],ring=ring_readback(f,points,zone),beforeCancel=points['beforeCancel'],cancelled=points['cancelled'],**dy,releasedError=max(math.dist(points[k+'Up'],origin) for k in cases),heldScale=factor)
        print('::notice title=Configured movement '+tag+'::'+json.dumps(obs),flush=True);assert factor-1>max(.003,3*abs(1-idle)+.002);return obs
    def simultaneous(tag):
        ref=live_references(r,p,intro);area=lambda name:str(posture_mask(ref[name]).histogram()[-1])
        steps=['walkingLook'+str(i) for i in range(1,7)]
        names=['rest','still','advancing','preCrouch','postCrouch','stillWalking',*steps,'walkEnded']
        f=take('walkCrouch',names,tag,('-e','standing',area('soloStand'),'-e','crouched',area('soloCrouch')))
        # Keep every complete disk. Timeouts, a lost stick, frames that still
        # show standing, and camera movement from changing height cannot pass.
        center={k:white_disk(f[k],full_screen=True)['center'] for k in names}
        print('::notice title=Three-contact stick centres::'+json.dumps(center),flush=True)
        for k,v in center.items():
            neutral=k in ('rest','still','walkEnded');assert math.dist(v,(210,522) if neutral else (210,498))<(6 if neutral else 7),(k,v)
        stand=posture_mask(f['rest']);assert all(crouched(posture_mask(f[k]),stand) for k in ('postCrouch','stillWalking',*steps))
        moved,_=room_scale(f['postCrouch'],f['stillWalking']);idle,_=room_scale(f['rest'],f['still']);still,_=room_scale(ref['soloCrouch'],ref['soloCrouchStill'])
        print('::notice title=World movement after crouch::'+json.dumps(dict(held=moved,idle=idle,stationaryCrouch=still)),flush=True)
        assert moved-1>max(.003,3*max(abs(1-idle),abs(1-still))+.002),(moved,idle,still)
        return dict(heldCenters=center,postureChanged=True,afterPostureScale=moved,look=horizontal_look([f['stillWalking'],*(f[n] for n in steps)]))
    def saved_stock_stick():
        from local_game import move_stock_stick
        from ring_readback import ring_fraction
        # A real native Controls Positioning edit in this disposable game. No
        # PlayerPrefs write, Better editor, or hard-coded test/host coordinate.
        original,moved=move_stock_stick(p,intro,'Left-Middle.roto','touch-saved-layout')
        leave_for_cold(r,p);r.base.start(p,r.STATS_ACTIVITY);title(p);start_room(r,p,intro)
        names=['rest','still','savedDown','savedDrag','savedHeld','savedRestore']
        f=take('savedStick',names,'custom-origin',('-e','cx',str(moved[0]),'-e','cy',str(moved[1])))
        pts={k:white_disk(v,full_screen=True)['center'] for k,v in f.items()};down=pts['savedDown'];rest=pts['still']
        ring=dict(mounted=ring_fraction(f['savedDown'],down),restored=ring_fraction(f['savedRestore'],pts['savedRestore']),duplicate=ring_fraction(f['savedDown'],rest))
        growth,_=room_scale(f['savedDrag'],f['savedHeld']);row=dict(original=original,edited=moved,centres=pts,ring=ring,heldScale=growth)
        print('::notice title=Floating from the actual saved native stick::'+json.dumps(row),flush=True)
        assert math.dist(original,moved)>120 and all(math.dist(pts[k],moved)<6 for k in ('rest','still','savedRestore')) and math.dist(down,(1010,536))<8,row
        assert abs(pts['savedHeld'][0]-down[0])<8 and pts['savedHeld'][1]<down[1]-12 and growth>1.003,row
        assert min(ring['restored'],ring['mounted'])>=.62 and ring['duplicate']<.32,row
        return row
    def change_zone():
        def node(name):return r.ui.wait(lambda n:n.get('package')==p and name in (n.get('text'),n.get('content-desc')))
        intro.tap(p,340,490);r.ui.tap(node('Dynamic Joystick  ·  1.0'));r.ui.tap(node('Settings'));node('✓  Bottom left');r.ui.tap(node('Bottom right'));node('✓  Bottom right');r.ui.tap(node('Back'));r.ui.tap(node('Close'));title(p)
    modes={}
    try:
        add(buttons);game=sign(1,'Install');start_room(r,p,intro);modes['buttons']=dict(game=game,button=button_test('buttons'))
        r.home();toggle(buttons,False);add(stick);game=sign(1,'Update');start_room(r,p,intro);modes['stick']=dict(game=game,stick=stick_test('left','stick'))
        r.home();toggle(buttons,True);game=sign(2,'Update');change_zone();start_room(r,p,intro);modes['both']=dict(game=game,stick=stick_test('right','switched'))
        leave_for_cold(r,p);r.base.start(p,r.STATS_ACTIVITY);title(p);start_room(r,p,intro);modes['both']['button']=button_test('both');leave_for_cold(r,p);r.base.start(p,r.STATS_ACTIVITY);title(p);start_room(r,p,intro);modes['both']['simultaneous']=simultaneous('simultaneous')
        if not reviewed:
            leave_for_cold(r,p);r.base.start(p,r.STATS_ACTIVITY);title(p);start_room(r,p,intro)
            modes['both']['savedStockStick']=saved_stock_stick()
    finally:r.adb('uninstall',probe)
    (r.OUT/'touch-mods.json').write_text(json.dumps(dict(touchProtocol=3,modes=modes,playerSha256=r.sha256(r.MANAGER),edition=r.EDITION,source=os.environ['GITHUB_SHA'],run=int(os.environ['GITHUB_RUN_ID'])),indent=2)+'\n')

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--reviewed-player'])
    try:run(reviewed=bool(sys.argv[1:]))
    except Exception:
        pid=r.shell('pidof',r.COPY)
        if re.fullmatch(r'\d+',pid):
            logs=r.adb('logcat','-d','--pid',pid,'-v','raw','-s','RotoControls:D').splitlines();print('::notice title=Touch route diagnostics::'+str([s for s in logs if s in ('Route: float begin','Route: walk end','Route: stick canvas')][-24:]),flush=True)
        r.screen('touch-stopped.png');print('::error title=Touch ownership trial::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-1600:],flush=True);raise
