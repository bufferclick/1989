"""Photograph menu cameras and reference panels. Only run on a disposable Windows runner."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess,sys,time,zipfile
import UnityPy
from PIL import ImageGrab

out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
base=Path(sys.argv[1]).parent/'reference-player';zipfile.ZipFile(sys.argv[1]).extractall(base)
exe=next(base.rglob('Granny Legacy.exe')); u=c.windll.user32;u.SetProcessDPIAware();CB=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)

def capture(clean=False, advanced=False):
    proc=subprocess.Popen([str(exe),'-screen-width','960','-screen-height','540','-screen-fullscreen','0','-force-d3d11','-logFile',str(base/'player.log')],cwd=exe.parent)
    try:
        time.sleep(28);windows=[]
        def check(h,_):
            pid=w.DWORD();u.GetWindowThreadProcessId(h,c.byref(pid));r=w.RECT();u.GetClientRect(h,c.byref(r))
            if pid.value==proc.pid and u.IsWindowVisible(h) and r.right>400:windows.append((r.right*r.bottom,h,r))
            return True
        u.EnumWindows(CB(check),0);_,h,r=max(windows);u.SetForegroundWindow(h);pt=w.POINT(0,0);u.ClientToScreen(h,c.byref(pt))
        def shot(name):
            u.SetCursorPos(pt.x+2,pt.y+2);time.sleep(.4);im=ImageGrab.grab((pt.x,pt.y,pt.x+r.right,pt.y+r.bottom)).convert('RGB');im.save(out/(('bg-' if clean else 'pc-')+name+'.jpg'),quality=94)
        def click(x,y,delay=1):
            u.SetCursorPos(int(pt.x+r.right*x),int(pt.y+r.bottom*y));time.sleep(.2);u.mouse_event(2,0,0,0,0);time.sleep(.18);u.mouse_event(4,0,0,0,0);time.sleep(delay)
        def esc():u.keybd_event(27,0,0,0);time.sleep(.15);u.keybd_event(27,0,2,0);time.sleep(1)
        if advanced:
            click(.20,.49);click(.555,.362);click(.89,.086);shot('advanced');click(.89,.086);shot('advanced2');return
        shot('hall')
        if clean:
            import imageio_ffmpeg
            video=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{r.right}x{r.bottom}','-framerate','12','-i','-','-an','-c:v','libx264','-preset','fast','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'hall.mp4')],stdin=subprocess.PIPE)
            for j in range(96):
                start=time.monotonic();video.stdin.write(ImageGrab.grab((pt.x,pt.y,pt.x+r.right,pt.y+r.bottom)).convert('RGB').tobytes());time.sleep(max(0,1/12-(time.monotonic()-start)))
            video.stdin.close();video.wait()
        click(.15,.09);shot('shop');click(.953,.441);click(.953,.441);click(.953,.441);click(.953,.441);shot('shop5')
        click(.286,.897);shot('capsule');click(.104,.783);shot('inventory');click(.104,.93);click(.104,.895);click(.13,.868)
        click(.369,.09);shot('achievements');click(.954,.058);shot('achievements2');click(.13,.868)
        if not clean:
            click(.08,.95);shot('language');click(.50,.54);click(.862,.891,4);shot('leaderboard');esc();click(.934,.891);shot('account');esc()
        else:
            click(.20,.49);click(.877,.914);shot('tips')
    finally:
        proc.terminate();proc.wait(timeout=30)

capture()
# In a fresh title session, photograph the runtime-generated graphics page.
capture(advanced=True)
# Hide the UI for clean background photographs, without changing the raycast targets.
# The original release is not modified. No player binary or scene is part of the APK.
level=next(base.rglob('level0'));env=UnityPy.load(str(level));sf=next(iter(env.files.values()))
root=next(o.read() for o in sf.objects.values() if o.type.name=='GameObject' and o.peek_name()=='UI' and any(k.component.deref().type.name=='Canvas' for k in o.read().m_Component) and o.read().m_IsActive)
cg=next(o.read() for o in sf.objects.values() if o.type.name=='CanvasGroup');owner=cg.m_GameObject.read();pair=next(k for k in owner.m_Component if k.component.m_PathID==cg.object_reader.path_id)
owner.m_Component.remove(pair);owner.save();root.m_Component.append(pair);root.save();cg.m_GameObject.m_PathID=root.object_reader.path_id;cg.m_Enabled=1;cg.m_Alpha=0;cg.m_BlocksRaycasts=True;cg.m_Interactable=True;cg.save();level.write_bytes(sf.save())
capture(True)
