"""Compare the six rendered preset tiles to the pinned game's decoded HUD art.
A synthetic gear/hand, a text placeholder, or swapping Use and Drop must not pass.
"""
import io,json,os,re,time
from pathlib import Path
from PIL import Image, ImageChops, ImageStat


def check(r,package=None):
    package=package or r.M
    refs=Path(os.environ['RUNNER_TEMP'])/'control-references';names={'Joystick':'Move','Settings':'Pause','Crouch':'Crouch','Main':'Interact','Drop':'Drop','Use':'Use'};areas={}
    for key,title in names.items():
        tag=title+' control';tile=r.ui.wait(lambda n:n.get('package')==package and n.get('content-desc')==tag and not n.get('text'),timeout=35)
        areas[key]=tuple(map(int,re.findall(r'-?\d+',tile.get('bounds'))))
    raw=r.base.snap(package);assert raw;(r.OUT/'original-preset-faces.png').write_bytes(raw);shot=Image.open(io.BytesIO(raw)).convert('RGB');result={}
    for key,(x,y,u,v) in areas.items():
        base=Image.new('RGBA',(u-x,v-y),(32,36,42,255));src=Image.open(refs/(key+'.png')).convert('RGBA');k=min(base.width/src.width,base.height/src.height);face=src.resize((round(src.width*k),round(src.height*k)) if key in ('Drop','Use') else base.size,Image.Resampling.BILINEAR);base.alpha_composite(face,((base.width-face.width)//2,(base.height-face.height)//2))
        # Ignore the selection border and boundary rounding. Compare visible ink,
        # not the large matching empty background of a missing narrow sprite.
        inner=(5,5,u-x-5,v-y-5);expected=base.convert('L').crop(inner);actual=shot.crop((x,y,u,v)).convert('L').crop(inner);mask=expected.point(lambda p:255 if p>85 else 0);observed=actual.point(lambda p:255 if p>85 else 0);union=ImageChops.lighter(mask,observed).histogram()[-1];common=ImageChops.darker(mask,observed).histogram()[-1];assert union>60
        iou=round(common/union,3);error=round(ImageStat.Stat(ImageChops.difference(actual,expected),ImageChops.lighter(mask,observed)).mean[0],2)
        result[key]={'inkIoU':iou,'inkError':error};assert iou>=.78 and error<35,(key,result[key],areas[key])
    print('::notice title=Rendered game button faces::'+json.dumps(result),flush=True);return result
