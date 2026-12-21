"""Click the *actual APK payload's* title on a disposable Windows runner.

Compare legible white lettering in distinct screen regions, not an event from
an instrumented or reimplemented menu. Nothing is injected into the player.
This checks the Windows payload, not Samsung graphics or Android input.
"""

import ctypes as c
import hashlib
import os
import shutil
import subprocess
import sys
import time
import zipfile
from ctypes import wintypes as w
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageGrab

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "recovery"))
import extract as release


def matches(im, reference, regions):
    # Check both directions so a white rectangle or black text cannot pass.
    def masks(pic, xy):
        gray = pic.crop(xy).convert("L")
        return np.asarray(gray) > 145, np.asarray(
            gray.filter(ImageFilter.MaxFilter(7))
        ) > 130

    for xy in regions:
        a, wide_a = masks(im, xy)
        b, wide_b = masks(reference, xy)
        if min(a.sum(), b.sum()) < 40 or min(wide_b[a].mean(), wide_a[b].mean()) < 0.72:
            return False
    return True


def check(apk, work):
    if os.name != "nt" or os.environ.get("GITHUB_ACTIONS") != "true":
        raise ValueError("Use only the disposable Windows runner")
    work.mkdir(parents=True, exist_ok=False)
    archive = work / "original.zip"
    player = work / "player"
    with zipfile.ZipFile(apk) as z:
        with z.open("assets/legacy/player.zip") as src, archive.open("xb") as dst:
            shutil.copyfileobj(src, dst)
        release.extract(archive, player, "project")
        archive.unlink()
        digest, size, name = (
            z.read("assets/legacy/presentation.tsv").decode().strip().split("\t")
        )
        data = z.read("assets/legacy/presentation.bin")
        if (
            name != "Granny Legacy_Data/globalgamemanagers"
            or len(data) != int(size)
            or hashlib.sha256(data).hexdigest() != digest
        ):
            raise ValueError("Wrong presentation override")
        (player / name).write_bytes(data)
    u = c.windll.user32
    u.SetProcessDPIAware()
    refs = HERE.parents[3] / "docs/pc-reference"
    out = Path("pc-menu-frames")
    out.mkdir(exist_ok=False)
    proc = subprocess.Popen(
        [
            str(player / "Granny Legacy.exe"),
            "-force-d3d11",
            "-screen-width",
            "960",
            "-screen-height",
            "540",
            "-screen-fullscreen",
            "0",
            "-logFile",
            str(work / "unity.log"),
        ],
        cwd=player,
    )
    callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

    def game_window():
        found = []

        def visit(h, _):
            pid = w.DWORD()
            u.GetWindowThreadProcessId(h, c.byref(pid))
            r = w.RECT()
            if (
                pid.value == proc.pid
                and u.IsWindowVisible(h)
                and u.GetClientRect(h, c.byref(r))
                and (r.right, r.bottom) == (960, 540)
            ):
                found.append(h)
            return True

        u.EnumWindows(callback(visit), 0)
        return found[0] if found else None

    def wait_for(screen, regions):
        deadline = time.monotonic() + 100
        with Image.open(refs / (screen + ".jpg")) as reference:
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError(
                        f"Windows player exited before {screen}: {proc.returncode}"
                    )
                h = game_window()
                if h:
                    u.SetForegroundWindow(h)
                    pt = w.POINT(0, 0)
                    u.ClientToScreen(h, c.byref(pt))
                    if u.GetForegroundWindow() == h:
                        im = ImageGrab.grab((pt.x, pt.y, pt.x + 960, pt.y + 540))
                        if matches(im, reference, regions):
                            im.save(out / (screen + ".png"))
                            return h, pt
                time.sleep(0.75)
        raise RuntimeError("Did not see reference lettering on " + screen)

    try:
        h, origin = wait_for("hall", [(118, 233, 272, 300), (561, 36, 915, 180)])
        if u.GetForegroundWindow() != h:
            raise RuntimeError("Game lost focus")
        u.SetCursorPos(origin.x + 192, origin.y + 265)
        time.sleep(0.15)
        u.mouse_event(2, 0, 0, 0, 0)
        time.sleep(0.12)
        u.mouse_event(4, 0, 0, 0, 0)
        wait_for(
            "options", [(395, 15, 570, 58), (677, 108, 890, 153), (750, 460, 935, 523)]
        )
        print(
            "::notice title=Original PC flow::Using game files from the signed APK, clicked Play and matched OPTIONS, Difficulty: Normal and Continue on the Windows screen. Not an A56 rendering test."
        )
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=20)


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
