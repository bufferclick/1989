"""Summarize only the disposable game's UI/render threads, not a process dump.

Use after a failed first Play, or after a successful control has already reached
Options. debuggerd is the stock Android diagnostic. If the shell cannot take a
backtrace, report that; do not alter the game, privileges, or device policy.
"""
import re
import subprocess
import time


# Android truncates /proc/TID/stat thread names to 15 bytes.
def role(name, tid, pid):
    if tid == pid: return 'Android main'
    return next((label for prefix, label in (
        ('UnityMain', 'Unity main'), ('UnityGfxDevice', 'Unity graphics'),
        ('GfxDeviceWorker', 'Unity graphics'), ('UnityChoreograp', 'Unity vsync'),
        ('RenderThread', 'Android render')) if name.startswith(prefix)), None)


def threads(text, pid):
    rows = {}
    for line in text.splitlines():
        fields = line.strip().split(None, 5)
        if len(fields) != 6 or fields[0] != pid or not fields[1].isdecimal(): continue
        _, tid, stat, cpu, wchan, cmd = fields
        label = role(cmd, tid, pid)
        if label and re.fullmatch(r'[A-Za-z+<NLls]{1,8}', stat) and re.fullmatch(r'[0-9:.\-]+', cpu):
            rows[tid] = dict(role=label, state=stat, cpu=cpu, wait=wchan if re.fullmatch(r'[0-9A-Za-z_+.-]{1,40}',wchan) else 'unknown')
    return rows


# Module families and named Android wait sites only. Never emit addresses,
# symbol offsets, method arguments, paths, or unidentified thread names.
LIBS = {'libunity', 'libil2cpp', 'libmain', 'libart', 'libc', 'libc++', 'libbinder',
        'libutils', 'libui', 'libgui', 'libandroid_runtime', 'libnativewindow',
        'libEGL', 'libGLESv2', 'libEGL_emulation', 'libGLESv2_emulation',
        'libOpenglSystemCommon', 'libndk_translation', 'libhwui', 'libaudioclient'}
SITES = ('dequeueBuffer','queueBuffer','eglSwapBuffers','eglMakeCurrent','waitForever',
         'sync_wait','futex','pthread_cond','pthread_mutex','sem_wait','epoll',
         'Looper::poll','nativePollOnce','waitForFrame','nativeRender','nativeSendMessage',
         'CallVoidMethod','CallStaticVoidMethod','Monitor::Wait','IPCThreadState::')


def backtrace(text, pid):
    selected = None; stacks = {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('"'):
            m = re.match(r'^"([^"]+)".*?\bsysTid=(\d+)\b', line)
            selected = role(m[1], m[2], pid) if m else None
            if selected: stacks.setdefault(selected, [])
        elif line.startswith('pid:'):
            m = re.match(r'pid: (\d+), tid: (\d+), name: (.*?)\s+>>>',line)
            selected = role(m[3],m[2],pid) if m and m[1]==pid else None
            if selected: stacks.setdefault(selected, [])
        elif selected and re.match(r'^#\d+\s+pc\s+[0-9a-f]+\s', line):
            libs = re.findall(r'/([\w.+-]+)\.so\b', line)
            lib = next((n for n in reversed(libs) if n in LIBS), 'other')
            site = next((v for v in SITES if v.lower() in line.lower()), None)
            value = ':'.join((lib,site)) if site else lib
            row = stacks[selected]
            if len(row)<24 and (not row or row[-1]!=value): row.append(value)
    return {k:v for k,v in stacks.items() if v}


def snapshot(r, pkg, pid):
    assert re.fullmatch(r'[1-9]\d*', pid) and r.shell('getprop','ro.kernel.qemu')=='1'
    def owned(): return r.base.foreground()==pkg and r.shell('pidof',pkg)==pid
    def sample():
        assert owned(), 'Not the expected foreground process'
        # CMD (not NAME) is the per-thread stat name in Android toybox.
        return threads(r.shell('ps','-AT','-o','PID,TID,STAT,TIME+,WCHAN,CMD'),pid)
    before=sample(); time.sleep(2); after=sample(); assert owned()
    result=dict(pid=int(pid),before=before,after=after)
    try:
        # A stack snapshot briefly stops threads. Nothing timed or judged
        # playable may be sampled from it. Never print the raw stdout/stderr.
        dump=subprocess.run(['adb','shell','debuggerd','-b',pid],capture_output=True,timeout=25)
        result['stacks']=backtrace(dump.stdout.decode(errors='replace'),pid)
        result['backtraceObserved']=dump.returncode==0 and bool(result['stacks'])
    except subprocess.TimeoutExpired: result['backtraceObserved']=False
    assert owned(), 'The sampled process changed'
    return result
