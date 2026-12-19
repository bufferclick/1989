# Disposable CI probe for distinguishing Android input dispatch from layout.
from pathlib import Path
import re, subprocess, time
from PIL import Image
from io import BytesIO

def adb(*a):return subprocess.check_output(['adb',*map(str,a)],timeout=25).decode(errors='replace')
pkg='com.buffer.grannylegacyrm';apk=next(Path('release').glob('*.apk'));adb('install',apk);adb('shell','wm','size','540x960');adb('shell','settings','put','secure','immersive_mode_confirmations','confirmed');adb('shell','am','start','-W','-n',pkg+'/android.app.NativeActivity');time.sleep(1.2)
def state():return re.findall(r'LegacyScene [^\n]+',adb('logcat','-d','-s','RustStdoutStderr:I'))[-1:]
def tap(x,y):
 adb('shell','input','tap',x,y);time.sleep(.45);print('::notice title=Input probe::'+str((x,y,state())),flush=True)
 print('probe',x,y,state())
tap(53,508);tap(72,437);tap(195,265);adb('shell','input','keyevent',4);time.sleep(.4);tap(50,508);tap(72,328)
if 'lang=EN flags=false' not in str(state()):
 d=adb('shell','dumpsys','input');Path('input-state.txt').write_text(d);print('::notice title=Input dispatch::'+' | '.join([x.strip() for x in d.splitlines() if 'MotionEvent(' in x][-8:])[:2800]);print('::notice title=Window regions::'+' | '.join([x.strip() for x in d.splitlines() if 'touchableRegion=' in x or 'FocusedWindow' in x][-14:])[:3500]);
 for x,y in [(35,326),(105,330),(80,315),(110,340),(42,310),(70,350)]:
  tap(x,y)
  if 'lang=EN flags=false' in str(state()):break
# Independently exercise the wide-cutout case even if the old EN return probe fails.
import runpy
smoke=runpy.run_path('tests/device-smoke.py');smoke['scenario']('wide-cutout','480x1068',False,True)
