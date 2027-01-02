"""Review a bounded, continuous preview of an actual Android encounter recording.
Prefer the exact MP4. If necessary, downsample spatially, never synthesize frames,
cut the approach, change playback speed, or reconstruct motion from stills.
"""
import base64,hashlib,json,shutil,subprocess,sys
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe

# Eight separately retained check steps, below annotation count and field limits.
PIECE=2880
PER_STEP=8
STEPS=8
LIMIT=PIECE*PER_STEP*STEPS//4*3


def prepare(folder,label):
    video=folder/f'play-{label}-encounter.mp4';output=folder/f'{label}-review.mp4'
    assert 0<video.stat().st_size<=8<<20
    source=hashlib.sha256(video.read_bytes()).hexdigest();setting='original'
    if video.stat().st_size<=LIMIT:shutil.copyfile(video,output)
    else:
        for width,crf in ((640,23),(512,25),(384,27),(320,29)):
            cmd=[get_ffmpeg_exe(),'-nostdin','-y','-loglevel','error','-i',str(video),'-map','0:v:0','-an','-vf',f'scale={width}:-2:flags=lanczos','-fps_mode','passthrough','-c:v','libx264','-preset','medium','-crf',str(crf),'-movflags','+faststart',str(output)]
            subprocess.run(cmd,check=True,timeout=45)
            if 0<output.stat().st_size<=LIMIT:
                setting=f'{width}px CRF {crf}, original timeline';break
    data=output.read_bytes();assert 0<len(data)<=LIMIT
    print('::notice title=Continuous '+label+' source::'+json.dumps(dict(movie=video.name,sourceSha256=source,sourceBytes=video.stat().st_size,encoding=setting,previewBytes=len(data),previewSha256=hashlib.sha256(data).hexdigest())),flush=True)


def emit(folder,label,group):
    assert 0<=group<STEPS;data=(folder/f'{label}-review.mp4').read_bytes();assert 0<len(data)<=LIMIT
    encoded=base64.b64encode(data).decode('ascii');first=group*PER_STEP*PIECE
    for off in range(first,min(first+PER_STEP*PIECE,len(encoded)),PIECE):
        print('::notice title=Continuous '+label+' bytes::'+str(off)+' '+encoded[off:off+PIECE],flush=True)


if __name__=='__main__':
    folder=Path(sys.argv[1]);label=sys.argv[2];assert label in ('dio','hierophant')
    if len(sys.argv)==3:prepare(folder,label)
    else:emit(folder,label,int(sys.argv[3]))
