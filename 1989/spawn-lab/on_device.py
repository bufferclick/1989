"""Exercise all stops via stock Play/Options, then triangulate the visible enemy marker.
Captures also include a camera at Granny for room identification. The coordinates by
 themselves do not establish that the four provisional room names are correct.
"""
import base64,io,json,math,os,sys,time,traceback
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE/'title-build/ci'),str(HERE/'intro-lab'),str(HERE/'mod-studio/tools')]
import device_test as d
# Both device modules are named device.py; load the intro helper explicitly after device_test imports its own UI helper.
import importlib.util
s=importlib.util.spec_from_file_location('intro_device',HERE/'intro-lab/device.py');intro=importlib.util.module_from_spec(s);s.loader.exec_module(intro)
TMP=Path(os.environ['RUNNER_TEMP']);OUT=TMP/'spawn-observations'
ROOMS=('Basement','Living room','Bedroom','Middle floor')
EXPECTED=((.530,7.314,.670),(-18.879,13.345,-7.755),(-10.249,20.164,.595),(2.915,12.484,-23.315))

def panel(im,x):
    # Each 180px square spans 70 world units. Find the cube in non-background pixels,
    # ignore panel borders and screen-space UI. Refuse a missing/occluded panel.
    xx=round(1440*x);yy=round(720*(1-.72-.25));t=im.crop((xx,yy,xx+180,yy+180));p=t.load()
    def green(a):return a[1]>140 and a[1]>max(a[0],a[2])+70
    if sum(green(p[i,j]) for i in range(5,175,5) for j in range(5,175,5))<1010:return []
    pts={(i,j) for i in range(2,178) for j in range(2,178) if not green(p[i,j])};centers=[]
    while pts:
        start=pts.pop();stack=[start];cc=[start]
        while stack:
            i,j=stack.pop()
            for k in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
                if k in pts:pts.remove(k);stack.append(k);cc.append(k)
        if not 4<=len(cc)<=350:continue
        xx1=[i for i,_ in cc];yy1=[j for _,j in cc]
        if max(xx1)-min(xx1)>22 or max(yy1)-min(yy1)>22:continue
        centers.append(((min(xx1)+max(xx1)+1)/2,(min(yy1)+max(yy1)+1)/2))
    return centers

def observed(im):
    t=panel(im,.37);f=panel(im,.50)
    # Reject ambiguous dots rather than choosing the one nearest the requested point.
    pairs=[(x,z,y) for x,z in t for x2,y in f if abs(x2-x)<2.4]
    if len(pairs)!=1:return None
    x,z,y=pairs[0];return [-12+(x-90)*70/180,14+(90-y)*70/180,-10+(90-z)*70/180]

def preview(tag,b):
    # Small screenshots of game content on the clean AVD only; no system UI or user files.
    im=Image.open(io.BytesIO(b)).convert('RGB');im.thumbnail((640,320));f=io.BytesIO();im.save(f,'JPEG',quality=69)
    data=base64.b64encode(f.getvalue()).decode('ascii')
    for i in range(0,len(data),4900):print('::notice title=Spawn view '+tag+'::'+str(i)+' '+data[i:i+4900],flush=True)

def track_center(im):
    rows=[y for y in range(478,584) if sum(im.getpixel((x,y))>169 for x in range(1130,1290))>145]
    # A stock-style track has a band 5–11 px high; one incidental white line is not a slider.
    groups=[]
    for y in rows:
        if groups and groups[-1][-1]==y-1:groups[-1].append(y)
        else:groups.append([y])
    good=[g for g in groups if 5<=len(g)<=12]
    return (good[0][0]+good[0][-1])//2 if len(good)==1 else None

def test():
    OUT.mkdir();d.OUT=intro.OUT=OUT
    d.install_stock(TMP/'granny-legacy-v1.3.3.apk');f=TMP/'spawn-trial.apk';info=d.identity(f);pkg=d.COPY
    assert info['package']==pkg and info['signerSha256']!=[d.CERT] and 'Success' in d.adb('install',f,timeout=180)
    report=[]
    # Start with a non-default selection, then back to default. A fixed basement or stale value cannot pass.
    for index in (2,0,3,1):
        label=f'stop-{index+1}';d.title(pkg,label+'-title.png');intro.tap(pkg,340,390)
        intro.frame(pkg,label+'-options',d.REFS/'after-play-8s.png',((1170,628,1393,687),(626,25,827,67)))
        # At stock 288 dpi the Item Preset handle centers at y434. The new control is 83 Canvas units below it.
        end=time.monotonic()+8;track=None
        while track is None and time.monotonic()<end:
            b=d.snap(pkg);assert b;track=track_center(Image.open(io.BytesIO(b)).convert('L'))
        if track is None:preview('no-track',b);raise AssertionError('No second slider track below Item Preset')
        x=round(1119+index*(1297-1119)/3)
        d.shell('input','swipe','1119',str(track),str(x),str(track),'410');time.sleep(.6);raw=d.snap(pkg);assert raw;(OUT/(label+'-selected.png')).write_bytes(raw)
        if index==2:preview('first-choice',raw)
        im=Image.open(io.BytesIO(raw)).convert('L');assert any(im.getpixel((x,y))>225 for y in range(track-9,track-3)), 'No handle at requested stop'
        intro.tap(pkg,1280,657);path,boxes,point=intro.SPECS['tips'];intro.frame(pkg,label+'-tips',path,boxes);intro.tap(pkg,*point)
        end=time.monotonic()+135;seen=[];matched=[];last=None
        while time.monotonic()<end and len(matched)<2:
            b=d.snap(pkg)
            if not b:time.sleep(.4);continue
            im=Image.open(io.BytesIO(b)).convert('RGB');assert im.size==(1440,720);pos=observed(im);last=b
            if pos:
                if len(seen)<20:seen.append([round(v,2) for v in pos])
                if math.dist(pos,EXPECTED[index])<2.8:
                    matched.append(pos);(OUT/(label+'-agent.png')).write_bytes(b)
        if last:
            (OUT/(label+'-last.png')).write_bytes(last);preview(label,last)
        print('::notice title=Observed Granny agent stop '+str(index+1)+'::'+json.dumps(seen),flush=True)
        assert len(matched)>=2,(ROOMS[index],'Actor did not appear at the selected marker',seen)
        intro.frame(pkg,label+'-hud',intro.HUD,intro.STICK);intro.tap(pkg,63,60);intro.frame(pkg,label+'-pause',intro.PAUSE,intro.OPTIONS)
        report.append({'stop':index+1,'candidateRoom':ROOMS[index],'expected':EXPECTED[index],'observed':matched})
    (OUT/'observed.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    try:test()
    except Exception:
        print('::error title=Spawn trial::'+' | '.join(traceback.format_exc(limit=7).splitlines())[-2200:],flush=True);raise
