"""Count visibly different pre-HUD room views in a comparison recording. A
lower bound on sampled scene changes, NOT a producer FPS or smoothness test.
"""
import math,subprocess
from PIL import Image

# Two disjoint scene interiors, clear of the Day card, loading text and controls.
SIZE=(180,90);BOXES=((41,9,83,43),(97,14,143,55));RATE=15


def features(image):
    result=[]
    for box in BOXES:
        p=image.crop(box).resize((20,14),Image.Resampling.BOX).tobytes();avg=sum(p)/len(p)
        v=[x-avg for x in p];norm=math.sqrt(sum(x*x for x in v));sd=norm/math.sqrt(len(v))
        result.append((avg,sd,tuple(x/norm for x in v) if sd>=5 else ()))
    return result


def measure(frames):
    last=None;dark=0;reset=False;n=0;first=latest=None;gap=0;start=None
    for i,image in enumerate(frames):
        cols=features(image)
        if all(avg<8 and sd<2 for avg,sd,_ in cols):
            # A Restart can initially show the OLD room behind the dialog. Only
            # count from the final dark scene transition before the new HUD.
            dark+=1
            if dark==2:reset=True;start=i-1;n=gap=0;first=latest=last=None
            continue
        dark=0
        if not reset or not all(v for _,_,v in cols):continue
        current=[v for _,_,v in cols]
        if last is not None and not all(sum(a*b for a,b in zip(old,new))<.975 for old,new in zip(last,current)):continue
        if first is None:first=i
        if latest is not None:gap=max(gap,i-latest)
        last=current;latest=i;n+=1
    return dict(darkTransition=start,distinctViews=n,firstRoom=first,lastChange=latest,
                largestChangeGapMs=round(1000*gap/RATE) if n>1 else None,sampleHz=RATE)


def read(video,hud):
    from imageio_ffmpeg import get_ffmpeg_exe
    assert 1<=hud<=135*RATE
    # run_take's preserved comparison video has a documented 15 Hz timeline.
    # Decode only the part before the separately matched *new* settled HUD.
    data=subprocess.check_output([get_ffmpeg_exe(),'-nostdin','-loglevel','error','-i',str(video),'-map','0:v:0','-an','-vf','scale=180:90:flags=area','-frames:v',str(hud),'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','-'],timeout=60)
    stride=SIZE[0]*SIZE[1];assert len(data)==hud*stride
    return measure(Image.frombytes('L',SIZE,data[i:i+stride]) for i in range(0,len(data),stride))
