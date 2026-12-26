"""Describe the last frame from the disposable Files test without uploading a save or logcat."""
import json
from pathlib import Path
import re
import subprocess
import sys

from PIL import Image, ImageStat


def read(path):
    with Image.open(path) as im:
        gray=im.convert('L')
        result={'screen':path.name,'pixels':gray.size,'averageBrightness':round(ImageStat.Stat(gray).mean[0],1)}
    # Only disposable, signed-out game UI; report text of that screenshot, never a document.
    words=subprocess.run(['tesseract',str(path),'stdout','--psm','11'],capture_output=True,check=True,timeout=20)
    result['visibleText']=re.sub(r'\s+',' ',words.stdout.decode('utf-8','replace')).strip()[:500]
    print('::notice title=Disposable game screen::'+json.dumps(result).replace('%','%25'),flush=True)


if __name__=='__main__':
    for arg in sys.argv[1:]:read(Path(arg))
