"""Compare the actual Shop balance and colour of matching static Shop pixels, not an
adapter counter or file contents. No stock game data or paid purchases are touched."""
import io,re,time,subprocess
from itertools import groupby
from PIL import Image,ImageOps,ImageChops
import device_test as d

SHOP=d.REFS.parent/'content-menus/shop-12s.png'

def tap(pkg,x,y):
    assert d.foreground()==pkg;d.shell('input','tap',str(x),str(y))

def title(pkg):
    d.get_frame(pkg,'current-title.png',d.REFS/'before-play.png',d.TITLE);time.sleep(.8)

def leave_for_cold(r,pkg):
    """Only after the preceding foreground check PASSED. Give the game's own
    onPause a chance to complete before deliberately creating a new process."""
    assert r.base.foreground()==pkg
    r.shell('input','keyevent','KEYCODE_HOME');end=time.monotonic()+15
    while r.base.foreground() not in ('com.android.launcher3','com.google.android.apps.nexuslauncher'):
        if time.monotonic()>=end:raise RuntimeError('Did not return to Android Home before cold launch')
        time.sleep(.25)

def balance(image):
    # Italic numerals are white in every rendering mode. Exclude saturated scenery
    # and count the distinct glyphs before OCR (a '1' must not be read as '17').
    r,g,b=Image.open(io.BytesIO(image)).convert('RGB').crop((365,25,535,76)).split()
    mask=ImageChops.darker(r,ImageChops.darker(g,b)).point(lambda p:255 if p>190 else 0)
    digits=sum(bool(value) for value,_ in groupby(mask.getprojection()[0]))
    box=mask.getbbox()
    if not box:return ''
    word=mask.crop(box);word=ImageOps.expand(ImageOps.invert(word.resize((4*word.width,4*word.height))),border=24,fill=255)
    b=io.BytesIO();word.save(b,'PNG')
    for mode in (7,8,6):
        text=subprocess.run(['tesseract','stdin','stdout','--psm',str(mode),'-c','tessedit_char_whitelist=0123456789'],input=b.getvalue(),capture_output=True,check=True,timeout=10).stdout.decode().strip()
        if text.isdecimal() and len(text)==digits:return text
    return ''

def shop(pkg,label,expected,*,buy=False,unlocked=False):
    boxes=((181,34,276,72),(665,607,787,664))
    title(pkg);tap(pkg,278,64);b,_=d.get_frame(pkg,label+'.png',SHOP,boxes)
    t=balance(b)
    if expected==0:
        # Compare the stock glyph for zero; OCR sometimes drops a lone italic zero.
        from PIL import ImageChops
        box=(375,33,459,70);glyph=lambda im: im.convert('L').crop(box).point(lambda p:255 if p>=176 else 0,'1')
        a,c=glyph(Image.open(SHOP)),glyph(Image.open(io.BytesIO(b)));u=ImageChops.logical_or(a,c).histogram()[-1]
        assert u>30 and ImageChops.logical_and(a,c).histogram()[-1]/u>.86,('Wrong starting balance',t)
    elif t!=str(expected):
        # The page can appear before its counter refreshes. Observe the same foreground
        # Shop for a few frames without another tap, credit, restart or preference write.
        deadline=time.monotonic()+10
        with Image.open(SHOP) as im:reference=im.convert('L')
        while time.monotonic()<deadline:
            time.sleep(.45);frame=d.snap(pkg)
            if frame and d.labels_match(frame,reference,boxes):
                t=balance(frame)
                if t==str(expected):
                    b=frame;(d.OUT/(label+'.png')).write_bytes(b);break
    if expected and t!=str(expected):
        # Diagnose a cold-only write separately. A reload must not count as a live credit.
        diag=d.adb('logcat','-d','-s','RotoLocalGame:I','*:S')[-350:]
        d.shell('input','keyevent','KEYCODE_HOME');time.sleep(2);d.start(pkg,'app.buffer.n1989.game.StatsActivity')
        title(pkg);tap(pkg,278,64);cold,_=d.get_frame(pkg,'shop-cold-probe.png',SHOP,((181,34,276,72),(665,607,787,664)))
        raise AssertionError(('Wrong live balance',expected,'live='+t,'cold='+balance(cold),diag))
    # The middle card visibly requires Grandpa before the local 5-coin purchase.
    lock_box=(550,419,862,551)
    def red_lock(frame):
        pix=Image.open(io.BytesIO(frame)).convert('RGB').crop(lock_box).getdata()
        return sum(r>150 and r>3*g and r>3*b for r,g,b in pix)
    if unlocked:assert red_lock(b)<180,'Grandpa prerequisite is still locked'
    if buy:
        assert expected==1000 and red_lock(b)>500
        assert d.labels_match(b,Image.open(SHOP).convert('L'),((250,500,462,554),)), 'Not the stock Buy Grandpa Option control'
        tap(pkg,357,525)
        until=time.monotonic()+18;last=None
        while time.monotonic()<until:
            last=d.snap(pkg);assert last is not None,'Unexpected external purchase prompt; stop'
            if balance(last)=='995' and red_lock(last)<180:break
            time.sleep(.55)
        else:
            if last:(d.OUT/'purchase-attempt.png').write_bytes(last)
            raise AssertionError('The local Shop did not deduct 5 coins and unlock the Grandpa option')
        (d.OUT/'shop-purchased.png').write_bytes(last)
    tap(pkg,168,626);title(pkg);return b

def award(pkg):
    ui=d.ui
    def node(s):return ui.wait(lambda n:n.get('package')==pkg and s in (n.get('text'),n.get('content-desc')))
    def center(n):
        x,y,u,v=map(int,re.findall(r'-?\d+',n.get('bounds')));assert u>x and v>y;return ((x+u)//2,(y+v)//2)
    # Park the test wallet in the unused left margin. The retained Visuals
    # frame at 15db393 showed its right edge covering the 60 FPS thumb. Check
    # its actual released bounds (Unity can miss the last move of a drag), not
    # just the requested endpoint. Never move or infer either gameplay slider.
    first=center(node('Mod menu'));target=(133,345);d.shell('input','swipe',*map(str,(*first,*target,1100)));time.sleep(.25)
    parked=node('Mod menu');after=center(parked);assert abs(after[0]-first[0])+abs(after[1]-first[1])>80
    x,y,u,v=map(int,re.findall(r'-?\d+',parked.get('bounds')));assert 0<=x<u<375 and 250<y<v<455,('Wallet overlaps stock controls',x,y,u,v)
    from shop_probe import LABEL
    ui.tap(node('Mod menu'));ui.tap(node(LABEL));ui.tap(node('Mod menu'));time.sleep(.6)
    return {'from':first,'to':after,'amount':1000}

def colours(before,on,after):
    # Fixed art: gold balance coin, left and right item art. Exclude animation, overlays,
    # white text, antialiased edges changing between samples and clipped result-only data.
    images=[Image.open(io.BytesIO(frame)).convert('RGB') for frame in (before,on,after)]
    import statistics
    off=[];expected=[];identity=[]
    for x1,y1,x2,y2 in [(301,20,363,79),(230,140,462,411),(969,141,1198,404)]:
        for x in range(x1,x2,2):
            for y in range(y1,y2,2):
                a,b,c=(im.getpixel((x,y)) for im in images)
                if max(abs(p-q) for p,q in zip(a,c))>4:continue
                luma=sum(w*v for w,v in zip((.213,.715,.072),a));ref=[min(255,max(0,2*v-luma)) for v in a]
                if max(abs(v-w) for v,w in zip(a,ref))<20:continue
                off.append(max(abs(p-q) for p,q in zip(a,c)));expected.append(max(abs(p-q) for p,q in zip(b,ref)));identity.append(max(abs(p-q) for p,q in zip(b,a)))
    r=dict(pixels=len(off),off=statistics.median(off),vsDouble=statistics.median(expected),vsUnchanged=statistics.median(identity));assert r['pixels']>250 and r['vsDouble']<8 and r['vsDouble']+12<r['vsUnchanged'],r;return r


def _stick(frame):
    from layout_vision import image,white_disk
    return white_disk(image(frame),full_screen=True)['center']


def enter_hud(pkg,intro,label):
    title(pkg);intro.tap(pkg,*intro.start_to_tips(pkg,label))
    return intro.frame(pkg,label,intro.HUD,intro.STICK)


def sensitivity(pkg,intro,label,change=False):
    """Read the actual Pause sensitivity thumb; volume is a separate rail at the right."""
    from statistics import median
    intro.tap(pkg,63,60)
    def thumb(frame,left,right):
        im=Image.open(io.BytesIO(frame)).convert('L');assert im.size==(1440,720)
        xs=[x for x in range(left,right) if min(im.getpixel((x,y)) for y in (212,224))>=110]
        return round(median(xs)) if 6<=len(xs)<=24 and xs[-1]-xs[0]<24 else None
    def read(suffix,expected=None):
        raw=intro.frame(pkg,label+suffix,intro.PAUSE,intro.OPTIONS);end=time.monotonic()+7
        while True:
            value=thumb(raw,416,621)
            if value is not None and (expected is None or abs(value-expected)<14):
                (d.OUT/(label+suffix+'.png')).write_bytes(raw);return value,raw
            if time.monotonic()>end:
                (d.OUT/(label+suffix+'-unchanged.png')).write_bytes(raw)
                handles=[n.get('bounds') for n in d.ui.tree() if n.get('package')==pkg and n.get('content-desc')=='Mod menu']
                raise AssertionError(('Sensitivity thumb did not reach requested position',value,expected,'reward handle',handles))
            time.sleep(.25);raw=d.snap(pkg);assert raw

    before,frame=read('-before');after=before
    if change:
        target=567 if before<521 else 464
        # On this 1.3.3 rail, the visible thumb and the thin track are separate
        # uGUI graphics. Check the actual hit pixel and the *other* knob before
        # sending one stationary finger press on the track. Read both during
        # contact and after release (a transient pressed tint isn't a saved value).
        def rail(frame):
            im=Image.open(io.BytesIO(frame)).convert('L');return max(im.getpixel((target,y)) for y in (217,218,219))>=170
        assert rail(frame);volume=thumb(frame,808,1032);assert volume is not None
        time.sleep(.65);still=d.snap(pkg);assert still and rail(still) and thumb(still,416,621)==before
        assert d.foreground()==pkg
        with subprocess.Popen(['adb','shell','input','touchscreen','swipe',str(target),'218',str(target),'218','2200']) as contact:
            time.sleep(.45);held=d.snap(pkg);assert held and contact.wait(timeout=8)==0
            (d.OUT/(label+'-contact.png')).write_bytes(held)
        print('::notice title=Native Pause rail::'+str(dict(before=before,wanted=target,contact=thumb(held,416,621),otherBefore=volume,otherContact=thumb(held,808,1032))),flush=True)
        after,released=read('-changed',target)
        assert abs(before-after)>60 and abs(after-target)<14 and thumb(released,808,1032)==volume,(before,after,target)
    intro.tap(pkg,945,493);intro.frame(pkg,label+'-resumed',intro.HUD,intro.STICK)
    return after


# Actual live HUD faces. Captioned purple selector icons are a regression.
LIVE_ICONS=[(x,y) for y in (269,397) for x in (512,720,928)]
def live_choices(image):
    def ink(x,y):
        tile=image.crop((x-39,y-25,x+39,y+25)).convert('RGB');pixels=list(tile.getdata())
        return sum(min(rgb)>110 and max(rgb)-min(rgb)<40 for rgb in pixels)>55 and sum(r>92 and g<70 and b>145 for r,g,b in pixels)<60
    return all(ink(x,y) for x,y in LIVE_ICONS)

def live_chooser(pkg,label):
    end=time.monotonic()+25
    while time.monotonic()<end:
        raw=d.snap(pkg)
        if raw and live_choices(Image.open(io.BytesIO(raw))):
            (d.OUT/(label+'.png')).write_bytes(raw);return raw
        time.sleep(.35)
    if raw:(d.OUT/(label+'-unmatched.png')).write_bytes(raw)
    raise AssertionError('Six live placement selectors did not appear')

def move_stock_stick(pkg,intro,name,label,*,better=False):
    """Use the stock device check's tap/green-preview/shake sequence, in THIS signed game.
    Observe the white gameplay stick before the edit, after Resume, and on a cold start of
    the same generation. Merely moving a preview or resetting on every launch is not enough.
    """
    import math
    from layout_experiment import Probe,CHOOSER_BOXES
    from stick_pack import HERE
    from layout_vision import point
    ref=d.REFS.parent/'layout-menu/layout-after-7s.png'

    class SignedProbe(Probe):
        # Match the title, purple selector and the top of Back. The bottom of the
        # stock Back crop is occupied by the optional meter in signed game frames.
        chooser_boxes=(CHOOSER_BOXES[0],(28,622,165,667))
        stick_button=LIVE_ICONS[4] if better else Probe.stick_button
        def state(self,b):
            if better and live_choices(Image.open(io.BytesIO(b))):return 'chooser'
            return super().state(b)
        def frame(self):return d.snap(pkg)
        def tap(self,xy,description):intro.tap(pkg,*xy)
        def open_editor(self):
            intro.tap(pkg,63,60);intro.frame(pkg,'layout-options',intro.PAUSE,intro.OPTIONS)
            intro.tap(pkg,719,383)
            if better:live_chooser(pkg,'layout-select')
            else:intro.frame(pkg,'layout-select',ref,self.chooser_boxes)

    original=_stick(intro.frame(pkg,label+'-original',intro.HUD,intro.STICK))
    probe=SignedProbe(d.OUT);profile=HERE/'packs'/name
    frame=probe.profile(label,profile,repeat_if_active=True);(d.OUT/(label+'-moved.png')).write_bytes(frame);moved=_stick(frame)
    assert math.dist(original,moved)>120 and math.dist(point(profile),moved)<40,(original,moved)
    return original,moved


def position(pkg,intro):
    import math
    # Set the slider in the initial Pause before entering the stock joystick
    # placement/accelerometer mode. Later change it again with the custom
    # layout loaded. These are two separate controls, both must survive cold.
    chosen=sensitivity(pkg,intro,'sensitivity',True)
    original,moved=move_stock_stick(pkg,intro,'Left-Middle.roto','layout')
    d.shell('input','keyevent','KEYCODE_HOME');time.sleep(2);d.start(pkg,'app.buffer.n1989.game.StatsActivity')
    saved=_stick(enter_hud(pkg,intro,'layout-saved'))
    assert math.dist(saved,moved)<=6,('Not saved by the game before signing',moved,saved)
    cold=sensitivity(pkg,intro,'sensitivity-cold');assert abs(chosen-cold)<=2
    return dict(control='movement stick',stockAt=original,movedAt=moved,sameSignCold=saved,sensitivityChosen=chosen,sensitivityCold=cold)


def retained_layout(pkg,intro,layout):
    from math import dist
    layout['afterSign']=_stick(enter_hud(pkg,intro,'layout-restored'))
    layout['sensitivityAfterSign']=sensitivity(pkg,intro,'sensitivity-after-sign')
    assert dist(layout['movedAt'],layout['afterSign'])<=6 and abs(layout['sensitivityChosen']-layout['sensitivityAfterSign'])<=2,('Global controls changed on re-sign',layout)
