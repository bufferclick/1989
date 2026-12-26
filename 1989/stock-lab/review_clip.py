"""Make a short labelled review of the verified five stock frames. Not a live recording.
Labels go in a separate band; the game pixels are only uniformly downscaled. No overlay
is composited over the game. The original independent PNGs and hashes remain the evidence.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile
from PIL import Image,ImageDraw,ImageFont
from verify_layout import FILES,verify


def build(folder,out,ffmpeg):
    report=verify(folder)
    if out.suffix!='.mp4' or out.exists():raise ValueError('Choose a new .mp4 path')
    headings=['Original gameplay HUD','Left-Middle.roto applied by the test driver','Same install, fresh game process','Low-Middle.roto applied by the test driver','Reset in the game’s own controls menu']
    fdir=Path('/usr/share/fonts/truetype/dejavu')
    label=ImageFont.truetype(str(fdir/'DejaVuSans-Bold.ttf'),23);small=ImageFont.truetype(str(fdir/'DejaVuSans.ttf'),15);num=ImageFont.truetype(str(fdir/'DejaVuSansMono.ttf'),17)
    with tempfile.TemporaryDirectory() as tmp:
        for i,(filename,heading) in enumerate(zip(FILES,headings)):
            card=Image.new('RGB',(960,594),'#141821')
            with Image.open(folder/filename) as im:card.paste(im.convert('RGB').resize((960,480),Image.Resampling.LANCZOS),(0,0))
            draw=ImageDraw.Draw(card);draw.rectangle((0,480,959,482),fill='#61c8ae');draw.text((18,494),f'{i+1}/5   {heading}',font=label,fill='white')
            x,y=report['frames'][filename];draw.text((940,494),f'({x}, {y}) px',anchor='ra',font=num,fill='#8ee2cc')
            draw.text((18,531),'Stock Mobile 1.3.3  •  foreground gameplay screenshots  •  stick center at original 1440 × 720',font=small,fill='#d4deec')
            draw.text((18,558),f'Run {report["run"]}  |  The lab reads the pack; the game receives touches and a shake. Not a title mod.',font=small,fill='#b2c0d4')
            card.save(Path(tmp)/f'{i:02d}.png')
        # Exactly three seconds per original still; no simulated transition/motion.
        subprocess.run([ffmpeg,'-nostdin','-hide_banner','-loglevel','error','-n','-framerate','1/3','-start_number','0','-i',str(Path(tmp)/'%02d.png'),'-vf','fps=12','-t','15','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True,timeout=90)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('folder',type=Path);cli.add_argument('output',type=Path);cli.add_argument('--ffmpeg',default='ffmpeg');a=cli.parse_args();build(a.folder,a.output,a.ffmpeg)
