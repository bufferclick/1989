import runpy,sys
from pathlib import Path
smoke=runpy.run_path('tests/device-smoke.py'); fn=smoke['scenario']; g=fn.__globals__;adb=g['adb'];adb('shell','settings','put','secure','immersive_mode_confirmations','confirmed');adb('shell','svc','power','stayon','true');adb('install','-r',sys.argv[1]);g['watch']=g['LiveLog']()
try:
 fn('wide-cutout','480x1068',False,True)
 fn('16x9','540x960',True)
except Exception as e:
 print('::error title=Handset state::'+str(e).replace('\n',' ')[:2000],flush=True);print('::notice title=Overlay states::'+' '.join(l.strip()for l in adb('shell','cmd','overlay','list').splitlines()if'cutout.emulation'in l),flush=True);print('::notice title=Cutout metrics::'+str((adb('shell','wm','size'),[l[l.find('DisplayCutout{'):l.find('DisplayCutout{')+180] for l in adb('shell','dumpsys','window','displays').splitlines() if 'DisplayCutout{' in l][:8],g['watch'].lines[:6]))[:2300],flush=True);g['shot']('failure');Path('device-ui/scenes.txt').write_text(''.join(g['watch'].lines));raise
finally:g['watch'].proc.terminate()
