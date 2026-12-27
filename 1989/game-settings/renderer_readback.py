"""Accept a Unity graphics-device line, or a bound EGL context on Unity's own render thread.
Android HWUI renders the dialog too. Its EGL version (or a GPU capability dump) isn't the game's.
"""
import re

ENTRY=re.compile(r'^\S+\s+\S+\s+(\d+)\s+(\d+)\s+[VDIWEF]\s+([^:]+?)\s*:\s*(.*)$')
THREAD=re.compile(r'\b(?:UnityMain|UnityGfxDeviceW\w*|GfxDeviceWorker)\b')
GL3=re.compile(r'\bOpenGL\s*ES(?:\s*-CM)?\s+3\.\d+\b',re.I)


def evidence(log,pid,threads):
    tids=set()
    for line in threads.splitlines():
        cells=line.split(None,2)
        if len(cells)==3 and cells[0]==pid and cells[1].isdigit() and THREAD.search(cells[2]):tids.add(cells[1])
    for line in log.splitlines():
        m=ENTRY.match(line)
        if not m or m[1]!=pid:continue
        tid,tag,msg=m[2],m[3].strip(),m[4]
        if tag=='Unity' and GL3.search(msg) and re.search(r'^\s*(Version:|OPENGL LOG:.*(?:Creating|Initialized).*graphics device)',msg,re.I):return msg[:240]
        if tag=='EGL_emulation' and tid in tids and re.search(r'\beglMakeCurrent:\s*0x[0-9a-f]+:\s*ver\s+3\s+\d+\b',msg,re.I):return f'Unity thread {tid}: '+msg[:200]
    raise ValueError('No Unity GLES3 device or bound GLES3 context on a Unity rendering thread')


def check(r,p):
    pid=r.shell('pidof',p);assert re.fullmatch(r'\d+',pid)
    threads=r.shell('ps','-AT','-o','PID,TID,CMD,NAME')
    log=r.adb('logcat','--pid',pid,'-d','-v','threadtime','Unity:V','EGL_emulation:V','RotoGraphics:V','*:S')
    # Keep only renderer-related lines of the disposable game for failure diagnosis.
    related=[s for s in log.splitlines() if re.search(r'GfxDevice|OpenGL|Vulkan|eglCreateContext|eglMakeCurrent|RotoGraphics',s,re.I)]
    (r.OUT/'graphics-device.txt').write_text('\n'.join(related[:160])+'\n')
    assert 'Requesting -force-gles30 on Unity startup' in log,'No readback of the game handing the request to Unity'
    try:return evidence(log,pid,threads)
    except ValueError:
        debug=[s for s in related if 'eglMakeCurrent' not in s][:6]+[s for s in related if 'eglMakeCurrent' in s][:3]
        print('::notice title=Graphics-device diagnostics::'+' | '.join(s[:220] for s in debug),flush=True);raise
