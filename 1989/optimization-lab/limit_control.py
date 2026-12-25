"""Read all six FPS slider captions from the stock game's visible Visuals screen.
A template for the benchmark must be reviewed by a person; a slider index isn't an FPS cap.
"""
import base64,hashlib,io,json,os,sys,time,traceback
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'title-build/ci'))
import device_test as d

BOX=(885,317,1162,365)

def run():
    d.OUT=Path(os.environ['RUNNER_TEMP'])/'limits';d.OUT.mkdir()
    d.install_stock(d.ORIGINAL);d.shell('svc','wifi','disable');d.shell('svc','data','disable');d.title(d.GAME,'stock-title.png')
    tap=lambda x,y:d.shell('input','tap',str(x),str(y));opts=d.REFS/'after-play-8s.png';vis=d.REFS/'after-visuals.png';vbox=((60,36,217,82),(621,24,831,72));boxes=((815,222,941,253),(626,25,827,67))
    time.sleep(2);tap(340,390);d.get_frame(d.GAME,'stock-options.png',opts,boxes);time.sleep(1);tap(870,240);d.get_frame(d.GAME,'stock-visuals.png',vis,vbox);images=[]
    for i,x in enumerate((922,964,1005,1045,1085,1126)):
        assert d.foreground()==d.GAME;tap(x,384);time.sleep(.9);raw=d.get_frame(d.GAME,f'stop-{i}.png',vis,vbox)[0]
        im=Image.open(io.BytesIO(raw)).convert('L');xs=[xx for xx in range(900,1140) if min(im.getpixel((xx,y)) for y in (376,391))>=229];assert xs and abs((min(xs)+max(xs))/2-x)<12,(i,x,xs)
        im=im.crop(BOX).point(lambda v:255 if v>=182 else 0,mode='1');buf=io.BytesIO();im.save(buf,'PNG',optimize=True);b=buf.getvalue();images.append(b);assert len(b)<2200
        print('::notice title=Stock FPS stop '+str(i)+'::'+json.dumps({'x':x,'box':BOX,'source':hashlib.sha256(raw).hexdigest(),'png':base64.b64encode(b).decode()}),flush=True)
    assert len(set(images))==6
if __name__=='__main__':
    try:run()
    except Exception:
        print('::error title=Stock limit control::'+' | '.join(traceback.format_exc(limit=5).splitlines())[-1700:]);raise
