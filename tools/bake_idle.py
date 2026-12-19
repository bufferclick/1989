"""Encode sampled poses as ETC1 pages; loads on all Android GLES2 devices without a video decoder."""
import shutil,struct,sys
from pathlib import Path
import etcpak
from PIL import Image
src,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=True,parents=True)
for name in ('hall.jpg','idle.json'):shutil.copy2(src/name,out/name)
for f in src.glob('pose-*.png'):
    im=Image.open(f).convert('RGBA'); w,h=im.size
    assert w%4==0 and h%4==0 and max(w,h)<=1024
    data=etcpak.compress_etc1_rgb(im.tobytes('raw','BGRA'),w,h)
    (out/f.with_suffix('.pkm').name).write_bytes(b'PKM 10'+struct.pack('>5H',0,w,h,w,h)+data)
