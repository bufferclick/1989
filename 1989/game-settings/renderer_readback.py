"""Read the restarted game's graphics device, not the Android dialog's HWUI context."""
import re

ENTRY = re.compile(r'^\S+\s+\S+\s+(\d+)\s+(\d+)\s+[VDIWEF]\s+([^:]+?)\s*:\s*(.*)$')
THREAD = re.compile(r'\b(?:UnityMain|UnityGfxDeviceW\w*|GfxDeviceWorker)\b')
GL3 = re.compile(r'\bOpenGL\s*ES\s+3\.\d+\b', re.I)
BOUND = re.compile(r'\beglMakeCurrent:\s*(0x[0-9a-f]+):\s*ver\s+3\s+\d+\b', re.I)


def entries(log, pid):
    for line in log.splitlines():
        m = ENTRY.match(line)
        if m and m[1] == pid:
            yield m[2], m[3].strip(), m[4].strip()


def render_threads(threads, pid):
    result = {}
    for line in threads.splitlines():
        cells = line.split(None, 2)
        if len(cells) == 3 and cells[0] == pid and cells[1].isdigit():
            name = THREAD.search(cells[2])
            if name: result[cells[1]] = name[0]
    return result


def evidence(log, pid, threads):
    tids = render_threads(threads, pid)
    for tid, tag, msg in entries(log, pid):
        if tag == 'RotoGraphics' and tid in tids and re.fullmatch(r'Current draw: client=3 surface=1440x720 GL_VERSION=OpenGL ES 3\.\d+[^\n]*', msg):
            return f'PID {pid}, {tids[tid]} {tid}: {msg[:190]}'
        if tag == 'Unity' and re.match(r'(?:Version|GL_VERSION)\s*:\s*OpenGL\s*ES\s+3\.\d+\b', msg, re.I):
            return f'PID {pid}: {msg[:200]}'
        if tag == 'Unity' and GL3.search(msg) and re.match(r'OPENGL LOG:\s*(?:Creating|Initialized) OpenGL ES 3\.\d+ [Gg]raphics [Dd]evice\b', msg):
            return f'PID {pid}: {msg[:200]}'
        if tag == 'EGL_emulation' and tid in tids and (bound := BOUND.search(msg)) and int(bound[1], 16):
            return f'PID {pid}, {tids[tid]} {tid}: {msg[:190]}'
    raise ValueError('No Unity GLES3 device or bound GLES3 context on a Unity rendering thread')


def diagnostics(log, pid):
    # Print context selection even when it is GLES2 or Vulkan. Exclude the extension
    # enumeration: it can dominate the report but doesn't identify the active API.
    pattern = re.compile(r'\bGL_VERSION|OpenGL|\bGL(?:ES)?\b|GLES[2-4]|\bEGL|\[EGL\]|Vulkan|Renderer|Device|Vendor|Version:|graphics|context',re.I)
    seen = set()
    for tid, tag, msg in entries(log,pid):
        if tag not in ('EGL_emulation','Unity','RotoGraphics'):continue
        if msg.startswith(('GL_', 'EGL_')) and len(msg.split())>5:continue
        if tag!='RotoGraphics' and not pattern.search(msg):continue
        if msg.startswith('app_time_stats:'):continue
        text=f'{tid} {tag}: {msg[:285]}'
        if text not in seen:
            seen.add(text);yield text


def check(r, p):
    pid = r.shell('pidof',p); assert re.fullmatch(r'\d+',pid)
    threads = r.shell('ps','-AT','-o','PID,TID,CMD,NAME')
    log = r.adb('logcat','--pid',pid,'-d','-v','threadtime','Unity:V','EGL_emulation:V','RotoGraphics:V','*:S')
    related = list(diagnostics(log,pid))
    (r.OUT/'graphics-device.txt').write_text('\n'.join(related)+'\n')
    assert any(tag=='RotoGraphics' and msg=='Requesting -force-gles30 on Unity startup' for _,tag,msg in entries(log,pid)), 'No readback of the game handing the request to Unity'
    try:return evidence(log,pid,threads)
    except ValueError:
        print('::notice title=Graphics render threads::'+str(render_threads(threads,pid)),flush=True)
        for i in range(0,min(len(related),80),8):
            print('::notice title=Graphics-device diagnostics::'+' | '.join(related[i:i+8]),flush=True)
        raise
