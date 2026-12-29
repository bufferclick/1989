"""Read the *displayed* loading message from a cold-launch recording.
Do not use accessibility text, APK strings or an OCR whitelist containing only the answer.
"""
import os,re,subprocess
import cv2,numpy as np
from imageio_ffmpeg import get_ffmpeg_exe


def caption(video,shot):
    # capture() records 720x360. Keep native resolution for punctuation.
    cmd=[get_ffmpeg_exe(),'-loglevel','error','-i',str(video),'-vf','fps=3,crop=360:90:180:135','-f','rawvideo','-pix_fmt','gray','pipe:1']
    frames=np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(-1,90,360);seen=set();seen_text=set()
    widths=[];text_read=False
    for g in frames:
        if g[0].max()>25 or g[-1].max()>25:continue
        # The rail is a thin continuous gray/white run immediately below the text.
        bands=[]
        for yy in range(40,78):
            bright=np.flatnonzero(g[yy]>42)
            if 80<=len(bright)<=230 and bright[-1]-bright[0]+1<=len(bright)+2 and abs(bright.mean()-180)<4:
                fill=int(np.sum(g[yy,bright]>190))
                if fill>4:bands.append((yy,fill,len(bright)))
        if not bands:continue
        top=min(b[0] for b in bands);rail=max(bands,key=lambda b:b[1]);widths.append(rail[1]);letters=g[:top-1]
        y,x=np.where(letters>82)
        if not 12<len(y) or not 65<np.ptp(x)+1<350 or not 6<np.ptp(y)+1<54:continue
        if not 1<=top-y.max()<=18:continue
        tile=letters[y.min():y.max()+1,x.min():x.max()+1];key=tile.tobytes()
        if key in seen:continue
        seen.add(key)
        tile=cv2.resize(255-tile,None,fx=5,fy=5,interpolation=cv2.INTER_CUBIC);img=cv2.copyMakeBorder(tile,20,20,20,20,cv2.BORDER_CONSTANT,value=255)
        png=cv2.imencode('.png',img)[1].tobytes()
        for psm in ('7','13'):
            text=subprocess.run(['tesseract','stdin','stdout','--psm',psm],input=png,capture_output=True,check=True,timeout=8,env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout.decode().strip();seen_text.add(text)
            if re.sub(r'\s+','',text)=='waitasec:3':
                shot.write_bytes(cv2.imencode('.png',g)[1].tobytes());text_read=True;break
    assert text_read and max(widths)-min(widths)>=12,('No readable caption above advancing strip',sorted(seen_text)[:15],widths)
    return 'wait a sec :3',[min(widths),max(widths)]
