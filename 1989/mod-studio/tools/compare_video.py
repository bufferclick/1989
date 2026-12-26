"""Review the two real 15 fps captures, separating camera arrival from the player HUD.
Compare presentation times, not simulated frames or an inferred engine tick rate. No game code.
Usage: python compare_video.py CHECKED_ARTIFACT_FOLDER NEW_OUTPUT_FOLDER
Requires Pillow and imageio-ffmpeg. Video labels stay outside the game pixels.
"""
import argparse,hashlib,json,math,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageStat
from imageio_ffmpeg import get_ffmpeg_exe

SIZE=(180,90);FPS=15
CARD=(75,61,104,78);ROOM=(49,5,144,48);STICK=(19,61,33,69)

def normalized(im):
    b=im.tobytes();avg=sum(b)/len(b);v=[x-avg for x in b];length=math.sqrt(sum(n*n for n in v))
    return ([x/length for x in v],length/math.sqrt(len(v))) if length else (v,0.)

def analyze(file):
    ff=get_ffmpeg_exe();w,h=SIZE;b=subprocess.check_output([ff,'-nostdin','-loglevel','error','-i',str(file),'-t','111','-vf',f'scale={w}:{h}:flags=area','-f','rawvideo','-pix_fmt','gray','-'],timeout=60)
    assert len(b)%(w*h)==0;ims=[Image.frombytes('L',SIZE,b[k:k+w*h]) for k in range(0,len(b),w*h)]
    target,_=normalized(ims[-2].crop(ROOM));rows=[]
    for im in ims:
        vec,sigma=normalized(im.crop(ROOM));stick=im.crop(STICK).tobytes();rows.append((ImageStat.Stat(im.crop(CARD)).stddev[0],sigma,sum(i*j for i,j in zip(vec,target)),sum(v>=180 for v in stick)/len(stick)))
    def first(pred,start):
        for i in range(start,len(rows)-2):
            if all(pred(*r) for r in rows[i:i+3]):return i
        raise ValueError('Expected stable visible landmark not found in '+file.name)
    # Start AFTER the bright tips screen: DAY 1 letters in the lower centre on an otherwise
    # black screen; Loading… lives elsewhere. Correlate an upper-room crop (no HUD, no day text)
    # against this take's own final view, insensitive to the brightness fade. Finally the stick.
    day=first(lambda card,room,_,stick:card>=7 and room<=.5 and stick<.02,2*FPS)
    upright=first(lambda card,room,match,stick:room>=4 and match>=.93,day)
    hud=first(lambda card,room,match,stick:stick>.90,upright)
    return dict(frames=len(ims),dayCard=day,upright=upright,hud=hud,secondsDayToUpright=round((upright-day)/FPS,2),secondsUprightToHUD=round((hud-upright)/FPS,2),secondsDayToHUD=round((hud-day)/FPS,2))

def review(source,dest):
    record=json.loads((source/'record.json').read_text());files=[source/(k+'-wake.mp4') for k in ('stock','fast')];dest.mkdir(parents=True,exist_ok=False)
    for f in files:assert hashlib.sha256(f.read_bytes()).hexdigest()==record['sha256'][f.name]
    marks=[analyze(f) for f in files];duration=min(22,min((m['frames']-m['dayCard'])/FPS for m in marks));w=512
    band=Image.new('RGB',(w*2,62),'#181917');d=ImageDraw.Draw(band);bold=ImageFont.truetype('DejaVuSans-Bold.ttf',18);small=ImageFont.truetype('DejaVuSans.ttf',14)
    for i,s in enumerate(('Original game','Signed copy • Buffer’s Speedrun mod')):
        d.text((i*w+12,7),s,font=bold,fill='white');d.text((i*w+12,34),'Day 1 aligned  /  real playback speed',font=small,fill='#d2d2cb')
    header=dest/'labels.png';band.save(header)
    cmd=[get_ffmpeg_exe(),'-nostdin','-n','-loglevel','error']
    for f,m in zip(files,marks):cmd+=['-ss',str(m['dayCard']/FPS),'-i',str(f)]
    cmd+=['-loop','1','-framerate',str(FPS),'-i',str(header),'-filter_complex',f'[0:v]scale={w}:-2,setsar=1[a];[1:v]scale={w}:-2,setsar=1[b];[a][b]hstack=inputs=2[game];[2:v][game]vstack=inputs=2[v]','-map','[v]','-t',str(duration),'-an','-r',str(FPS),'-c:v','libx264','-crf','20','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(dest/'wake-comparison.mp4')]
    subprocess.run(cmd,check=True,timeout=90);header.unlink();result=dict(run=record['run'],fps=FPS,stock=marks[0],fast=marks[1],sourceSha256={f.name:record['sha256'][f.name] for f in files},comparisonSha256=hashlib.sha256((dest/'wake-comparison.mp4').read_bytes()).hexdigest());(dest/'landmarks.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('dest',type=Path);a=p.parse_args();print(review(a.source,a.dest))
