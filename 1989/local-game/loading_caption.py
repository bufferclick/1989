"""Read the *displayed* loading message from a cold-launch recording.
Do not use accessibility text, APK strings or an OCR whitelist containing only the answer.
"""
import os,re,subprocess
import cv2,numpy as np
from imageio_ffmpeg import get_ffmpeg_exe


def rail_rows(g):
    # The old progress rail in this 720x360 recording was a long, nearly
    # continuous centered line just below the letters. Count gray as well as
    # white, so even an empty/non-advancing bar fails the caption-only check.
    rows=[]
    for y in range(40,78):
        x=np.flatnonzero(g[y]>42)
        if 80<=len(x)<=230 and x[-1]-x[0]+1<=len(x)+2 and abs(x.mean()-180)<4:rows.append(y)
    return rows


def caption(video,shot):
    # capture() records 720x360. Keep native resolution for punctuation.
    cmd=[get_ffmpeg_exe(),'-loglevel','error','-i',str(video),'-vf','fps=3,crop=360:90:180:135','-f','rawvideo','-pix_fmt','gray','pipe:1']
    frames=np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(-1,90,360);readings={};count=0
    for g in frames:
        if g[0].max()>25 or g[-1].max()>25:continue
        bars=rail_rows(g);letters=g[:bars[0]-1] if bars else g
        y,x=np.where(letters>82)
        if not 12<len(y) or not 65<np.ptp(x)+1<350 or not 6<np.ptp(y)+1<54:continue
        tile=letters[y.min():y.max()+1,x.min():x.max()+1];key=(tile.shape,tile.tobytes())
        if key not in readings:
            img=cv2.resize(255-tile,None,fx=5,fy=5,interpolation=cv2.INTER_CUBIC);img=cv2.copyMakeBorder(img,20,20,20,20,cv2.BORDER_CONSTANT,value=255)
            png=cv2.imencode('.png',img)[1].tobytes()
            for psm in ('7','13'):
                text=subprocess.run(['tesseract','stdin','stdout','--psm',psm],input=png,capture_output=True,check=True,timeout=8,env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout.decode().strip()
                readings[key]=re.sub(r'\s+','',text)
                if readings[key]=='waitasec:3':break
        if readings[key]=='waitasec:3':
            assert not bars,'Unexpected progress rail below the loading caption'
            if not count:shot.write_bytes(cv2.imencode('.png',g)[1].tobytes())
            count+=1
    assert count,('Text-only loading caption not read as wait a sec :3',sorted(set(readings.values()))[:15])
    return 'wait a sec :3',count


def hands_free(lines):
    """Same cold PID. Bounded automatic removal, real title, THEN first touch.
    A fired timeout for the caption is legitimate; a timeout for the game is not.
    """
    attached='Loading caption attached';ready='Play branch ready'
    hidden=[(i,re.fullmatch(r'Loading caption cleared (scene|title|deadline) (\d+)',s))
            for i,s in enumerate(lines) if s.startswith('Loading caption cleared ')]
    inputs=[i for i,s in enumerate(lines) if s.startswith('First dispatch down ')]
    assert len(hidden)==len(inputs)==lines.count(attached)==lines.count(ready)==1
    i,m=hidden[0];assert m and lines.index(attached)<i<lines.index(ready)<inputs[0] and 'Fail open without Play signal' not in lines
    ms=int(m[2]);assert 0<=ms<=5500,('Caption remained visible beyond its deadline',ms)
    return dict(reason=m[1],visibleMs=ms,beforeFirstTouch=True)
