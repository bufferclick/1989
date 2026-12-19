"""Capture just the PC menu's client area on a disposable Windows test runner."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess,sys,time,zipfile
from PIL import ImageGrab

out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
base=Path(sys.argv[1]).parent/'reference-player';zipfile.ZipFile(sys.argv[1]).extractall(base)
exe=next(base.glob('*/*.exe') ) if not list(base.rglob('Granny Legacy.exe')) else next(base.rglob('Granny Legacy.exe'))
u=c.windll.user32;u.SetProcessDPIAware(); CB=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
p=subprocess.Popen([str(exe),'-screen-width','1104','-screen-height','621','-screen-fullscreen','0','-force-d3d11','-logFile',str(base/'player.log')],cwd=exe.parent)
try:
    for sec in (12,15,10):
        time.sleep(sec); windows=[]
        def check(h,unused):
            pid=w.DWORD();u.GetWindowThreadProcessId(h,c.byref(pid));r=w.RECT();u.GetClientRect(h,c.byref(r));
            if pid.value==p.pid and u.IsWindowVisible(h) and r.right>300:windows.append((r.right*r.bottom,h,r))
            return True
        u.EnumWindows(CB(check),0)
        if windows:
            _,h,r=max(windows);u.SetForegroundWindow(h);pt=w.POINT(0,0);u.ClientToScreen(h,c.byref(pt));time.sleep(.3)
            ImageGrab.grab((pt.x,pt.y,pt.x+r.right,pt.y+r.bottom)).convert('RGB').save(out/f'menu-{sec}.jpg',quality=88)
finally:
    p.terminate();p.wait(timeout=30)
