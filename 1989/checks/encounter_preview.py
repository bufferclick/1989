"""Review a bounded, continuous preview of an actual Android encounter recording.
Prefer the exact MP4. If necessary, downsample spatially, never synthesize frames,
cut the approach, change playback speed, or reconstruct motion from stills.
"""
import base64,hashlib,json,re,shutil,subprocess,sys
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe

# GitHub retains at most 50 annotations per job, including its own notices.
PIECE=2880
PER_STEP=5
STEPS=8
LIMIT=PIECE*PER_STEP*STEPS//4*3


def timeline(path):
    p=subprocess.run([get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','info','-i',str(path),'-map','0:v:0','-an','-vf','showinfo','-frames:v','1501','-fps_mode','passthrough','-f','null','-'],capture_output=True,text=True,check=True,timeout=30)
    times=[float(t) for t in re.findall(r'\bn:\s*\d+\s+pts:\s*-?\d+\s+pts_time:\s*([-+.\deE]+)',p.stderr)]
    assert 2<=len(times)<=1500 and 1<=times[-1]-times[0]<=8.1 and all(a<b for a,b in zip(times,times[1:]))
    return times


def prepare(folder,label):
    video=folder/f'play-{label}-encounter.mp4';output=folder/f'{label}-review.mp4'
    assert 0<video.stat().st_size<=8<<20
    source=hashlib.sha256(video.read_bytes()).hexdigest();setting='original'
    if video.stat().st_size<=LIMIT:shutil.copyfile(video,output)
    else:
        for width,crf in ((640,23),(512,25),(384,27),(320,29)):
            cmd=[get_ffmpeg_exe(),'-nostdin','-y','-loglevel','error','-i',str(video),'-map','0:v:0','-an','-vf',f'scale={width}:-2:flags=lanczos','-fps_mode','passthrough','-enc_time_base:v','demux','-c:v','libx264','-preset','medium','-crf',str(crf),'-movflags','+faststart',str(output)]
            subprocess.run(cmd,check=True,timeout=45)
            if 0<output.stat().st_size<=LIMIT:
                setting=f'{width}px CRF {crf}, original timeline';break
    data=output.read_bytes();assert 0<len(data)<=LIMIT
    original,review=timeline(video),timeline(output);assert len(original)==len(review)
    error=max(abs(a-b) for a,b in zip(original,review));assert error<=.002,'Presentation timestamps changed'
    print('::notice title=Continuous '+label+' source::'+json.dumps(dict(movie=video.name,sourceSha256=source,sourceBytes=video.stat().st_size,encoding=setting,frames=len(original),lastPtsSeconds=original[-1],maxPtsErrorMs=round(1000*error,3),previewBytes=len(data),previewSha256=hashlib.sha256(data).hexdigest())),flush=True)


def emit(folder,label,group):
    assert 0<=group<STEPS;data=(folder/f'{label}-review.mp4').read_bytes();assert 0<len(data)<=LIMIT
    encoded=base64.b64encode(data).decode('ascii');first=group*PER_STEP*PIECE
    for off in range(first,min(first+PER_STEP*PIECE,len(encoded)),PIECE):
        print('::notice title=Continuous '+label+' bytes::'+str(off)+' '+encoded[off:off+PIECE],flush=True)


if __name__=='__main__':
    folder=Path(sys.argv[1]);label=sys.argv[2];assert label in ('dio','hierophant')
    if len(sys.argv)==3:prepare(folder,label)
    else:emit(folder,label,int(sys.argv[3]))
