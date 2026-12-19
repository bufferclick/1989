"""Sample the original title idle on a disposable Windows reference runner.
Only an unchanged hallway plate and tightly cropped moving poses are exported.
The PC player is never shipped. Slowing the *reference* clock lets a software
GPU sample genuine intermediate poses rather than duplicating 12 fps frames.
"""

from ctypes import wintypes as w
import ctypes as c
import json, math, subprocess, sys, time, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageGrab
import UnityPy

RATE, SCALE = 12, 0.2
BOX = (390, 120, 570, 456)


def run(archive, out):
    base = archive.parent / "capture"
    zipfile.ZipFile(archive).extractall(base)
    exe = next(base.rglob("Granny Legacy.exe"))
    lev = next(base.rglob("level0"))
    sf = next(iter(UnityPy.load(str(lev)).files.values()))
    root = next(
        o.read()
        for o in sf.objects.values()
        if o.type.name == "GameObject"
        and o.peek_name() == "UI"
        and o.read().m_IsActive
        and any(k.component.deref().type.name == "Canvas" for k in o.read().m_Component)
    )
    # Suppress every authored UI layer. Leave active scripts on their normal lifecycle.
    cg = next(o.read() for o in sf.objects.values() if o.type.name == "CanvasGroup")
    owner = cg.m_GameObject.read()
    pair = next(
        k for k in owner.m_Component if k.component.m_PathID == cg.object_reader.path_id
    )
    owner.m_Component.remove(pair)
    owner.save()
    root.m_Component.append(pair)
    root.save()
    cg.m_GameObject.m_PathID = root.object_reader.path_id
    cg.m_Enabled = 1
    cg.m_Alpha = 0
    cg.save()
    lev.write_bytes(sf.save())
    managers = lev.parent / "globalgamemanagers"
    sf = next(iter(UnityPy.load(str(managers)).files.values()))
    tm = next(o.read() for o in sf.objects.values() if o.type.name == "TimeManager")
    tm.m_TimeScale = SCALE
    tm.save()
    managers.write_bytes(sf.save())
    out.mkdir(exist_ok=True, parents=True)
    u = c.windll.user32
    u.SetProcessDPIAware()
    CB = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    proc = subprocess.Popen(
        [
            str(exe),
            "-screen-width",
            "960",
            "-screen-height",
            "540",
            "-screen-fullscreen",
            "0",
            "-force-d3d11",
            "-logFile",
            str(base / "capture.log"),
        ],
        cwd=exe.parent,
    )
    try:
        time.sleep(28)
        windows = []

        def check(h, _):
            pid = w.DWORD()
            u.GetWindowThreadProcessId(h, c.byref(pid))
            r = w.RECT()
            u.GetClientRect(h, c.byref(r))
            if pid.value == proc.pid and u.IsWindowVisible(h) and r.right == 960:
                windows.append(h)
            return True

        u.EnumWindows(CB(check), 0)
        h = windows[0]
        pt = w.POINT(0, 0)
        u.ClientToScreen(h, c.byref(pt))
        u.SetForegroundWindow(h)
        u.SetCursorPos(pt.x + 1, pt.y + 1)
        crop = tuple(p + (pt.x if i % 2 == 0 else pt.y) for i, p in enumerate(BOX))
        start = time.perf_counter()
        frames = []
        features = []
        backgrounds = {}
        for i in range(400):
            if i % 6 == 0:
                im = ImageGrab.grab((pt.x, pt.y, pt.x + 960, pt.y + 540)).convert("RGB")
                backgrounds[i] = im
                im = im.crop(BOX)
            else:
                im = ImageGrab.grab(crop).convert("RGB")
            frames.append(im)
            features.append(
                np.asarray(im.resize((90, 168)).convert("L"), dtype=np.float32)
            )
            time.sleep(max(0, start + (i + 1) / RATE - time.perf_counter()))
    finally:
        proc.terminate()
        proc.wait(timeout=30)
    f = np.array(features)
    best = None
    for a in sorted(backgrounds):
        for b in range(a + 85, min(len(f) - 4, a + 242)):
            # Match not only endpoint pose but direction of travel over the seam.
            loss = float(np.mean(abs(f[a : a + 4] - f[b : b + 4])))
            motion = float(np.mean(abs(f[(a + b) // 2] - f[a])))
            if motion < 0.10:
                continue
            if best is None or loss < best[0]:
                best = (loss, a, b)
    if best is None:
        raise ValueError("No moving title pose cycle in capture")
    _, a, b = best
    selected = frames[a:b]
    backgrounds[a].save(out / "hall.jpg", quality=95)
    # Each page fits even an ES2 device's guaranteed 2048 maximum texture size.
    tilew, tileh = BOX[2] - BOX[0] + 4, BOX[3] - BOX[1] + 4
    cols, rows = 1024 // tilew, 1024 // tileh
    per = cols * rows
    for off in range(0, len(selected), per):
        cells = selected[off : off + per]
        page = Image.new("RGB", (cols * tilew, math.ceil(len(cells) / cols) * tileh))
        for i, im in enumerate(cells):
            page.paste(im, (i % cols * tilew + 2, i // cols * tileh + 2))
        page.save(out / f"pose-{off // per}.png")
    meta = {
        "frames": len(selected),
        "rate": RATE / SCALE,
        "cols": cols,
        "per_page": per,
        "crop": list(BOX),
        "tile": [tilew, tileh],
        "plate": [960, 540],
    }
    (out / "idle.json").write_text(json.dumps(meta))
    print(f"::notice title=Title motion::{meta}, seam error {best[0]:.4f}")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
