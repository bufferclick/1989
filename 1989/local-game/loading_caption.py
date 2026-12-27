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
    for g in frames:
        if g[0].max()>25 or g[-1].max()>25:continue
        y,x=np.where(g>82)
        if not 12<len(y) or not 65<np.ptp(x)+1<350 or not 6<np.ptp(y)+1<54:continue
        tile=g[y.min():y.max()+1,x.min():x.max()+1];key=tile.tobytes()
        if key in seen:continue
        seen.add(key)
        tile=cv2.resize(255-tile,None,fx=5,fy=5,interpolation=cv2.INTER_CUBIC);img=cv2.copyMakeBorder(tile,20,20,20,20,cv2.BORDER_CONSTANT,value=255)
        png=cv2.imencode('.png',img)[1].tobytes()
        for psm in ('7','13'):
            text=subprocess.run(['tesseract','stdin','stdout','--psm',psm],input=png,capture_output=True,check=True,timeout=8,env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout.decode().strip();seen_text.add(text)
            if re.sub(r'\s+','',text)=='waitasec:3':
                shot.write_bytes(cv2.imencode('.png',g)[1].tobytes());return 'wait a sec :3'
    raise AssertionError(('Loading caption not read as wait a sec :3',sorted(seen_text)[:15]))
