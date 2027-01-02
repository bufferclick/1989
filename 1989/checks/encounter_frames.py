"""Sample every second of one retained 8 s ordinary-player-camera excerpt.
No masks or edits to the frames. The full movies stay in their source artifact.
"""
import base64,hashlib,io,json,subprocess,sys
from pathlib import Path
from PIL import Image
from imageio_ffmpeg import get_ffmpeg_exe


def read(folder,label):
    assert label in ('dio','hierophant');video=folder/f'play-{label}-encounter.mp4'
    assert 0<video.stat().st_size<=8<<20
    sha=hashlib.sha256(video.read_bytes()).hexdigest();size=(320,160);n=3*320*160
    raw=subprocess.check_output([get_ffmpeg_exe(),'-nostdin','-loglevel','error','-i',str(video),'-map','0:v:0','-an','-vf','fps=1,scale=320:160','-frames:v','8','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],timeout=15)
    assert len(raw)%n==0 and 2<=len(raw)//n<=8
    for i in range(len(raw)//n):
        buf=io.BytesIO();Image.frombytes('RGB',size,raw[i*n:i*n+n]).save(buf,'JPEG',quality=74,optimize=True);image=buf.getvalue()
        (folder/f'{label}-clip-{i}.jpg').write_bytes(image)
    print('::notice title=Source encounter::'+json.dumps(dict(video=video.name,sha256=sha,seconds=len(raw)//n)),flush=True)


def emit(folder,label,index):
    f=folder/f'{label}-clip-{index}.jpg'
    if not f.is_file():return
    data=f.read_bytes();s=base64.b64encode(data).decode();assert len(s)<=8*2950
    print(f'::notice title=Movie {label} second {index}::'+hashlib.sha256(data).hexdigest())
    for at in range(0,len(s),2950):print(f'::notice title=Movie {label} second {index} part::{at} '+s[at:at+2950])
if __name__=='__main__':
    folder=Path(sys.argv[1]);label=sys.argv[2]
    if len(sys.argv)==3:read(folder,label)
    else:emit(folder,label,int(sys.argv[3]))
