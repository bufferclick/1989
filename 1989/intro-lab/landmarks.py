"""Rendered handoff in a 15-fps recording, even when the Day 1 card lasts <3 frames.
Record the *actual* landmark name. Never relabel the end of Loading as a visible Day card.
"""
import subprocess
from PIL import Image,ImageStat
from compare_video import CARD,ROOM,STICK,SIZE,FPS,normalized,get_ffmpeg_exe


def settled_hud(rows):
    # The old joystick/room is visible *behind* the restart confirmation. Only the
    # final uninterrupted playing segment after the scene transition is the new HUD.
    matches=[s>=4 and m>=.93 and k>.90 for s,m,k,*_ in rows]
    assert len(rows)>2*FPS and all(matches[-3:]), 'No settled playable HUD at the end of the recording'
    last_gap=max((i for i in range(len(rows)-1) if not matches[i] and not matches[i+1]), default=-1)
    for i in range(last_gap+1,len(rows)-2):
        if all(matches[i:i+3]):return i
    raise ValueError('Missing new HUD after the intro')


def analyze_intro(video, loading_ref):
    loading=(138,64,165,76)
    with Image.open(loading_ref) as im:template,_=normalized(im.convert('L').resize(SIZE,Image.Resampling.BOX).crop(loading))
    raw=subprocess.check_output([get_ffmpeg_exe(),'-nostdin','-loglevel','error','-i',str(video),'-vf',f'scale={SIZE[0]}:{SIZE[1]}:flags=area','-f','rawvideo','-pix_fmt','gray','-'],timeout=65)
    n=SIZE[0]*SIZE[1];assert len(raw)%n==0;ims=[Image.frombytes('L',SIZE,raw[k:k+n]) for k in range(0,len(raw),n)];target,_=normalized(ims[-2].crop(ROOM));rows=[]
    for im in ims:
        room,sigma=normalized(im.crop(ROOM));txt,contrast=normalized(im.crop(loading));stick=im.crop(STICK).tobytes();card=ImageStat.Stat(im.crop(CARD)).stddev[0]
        rows.append((sigma,sum(x*y for x,y in zip(target,room)),sum(i>=180 for i in stick)/len(stick),contrast,sum(x*y for x,y in zip(template,txt)),card))
    def first(pred,lo,count=3):
        for i in range(lo,len(rows)-count+1):
            if all(pred(*r) for r in rows[i:i+count]):return i
        return None
    hud=settled_hud(rows)
    load=[i for i,(s,m,k,c,shape,_) in enumerate(rows[:hud]) if s<=1. and c>=4 and shape>=.79 and k<.05]
    day=first(lambda s,m,k,c,shape,a:s<=.8 and k<.02 and a>=6,2*FPS,1)
    if day is not None and day>=hud:day=None
    start,mark=(load[-1]+1,'loading text dismissed') if load else (day,'visible day card')
    upright=first(lambda s,m,k,*_:s>=4 and m>=.93,start or 2*FPS)
    return dict(frames=len(ims),hud=hud,upright=upright,dayCard=day,lastLoading=load[-1] if load else None,introFrame=start,landmark=mark if start is not None else None,
                secondsDayToHUD=round((hud-day)/FPS,2) if day is not None else None,secondsIntroToHUD=round((hud-start)/FPS,2) if start is not None else None)
