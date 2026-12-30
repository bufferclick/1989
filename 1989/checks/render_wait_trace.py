"""Reduce Android atrace to named graphics scopes and scheduling of this game's threads.

Never emit arbitrary trace labels, paths, addresses, other processes or the trace itself.
An unfinished graphics scope is a location at trace end, not a symbolized native stack.
"""
import re

LINE=re.compile(rb'-(\d+)\s+(?:\([^)]*\)\s+)?\[\d+\].*?\s(\d+\.\d+):\s+(\w+):\s*([^\r\n]*)')
# Match dequeue before queue; a queueBuffer is not a wait for a free slot.
SCOPES=('eglSwapBuffers','eglMakeCurrent','waitForFreeSlot','dequeueBuffer','queueBuffer',
        'acquireBuffer','releaseBuffer','cancelBuffer','lockBuffer','waitForever',
        'waitForGpu','sync_wait','vkQueuePresent','postFramebuffer','DrawFrame','nativeRender')
WAITS=('futex','ep_poll','binder','dma_fence','sync_file','hrtimer','pipe_read','socket')


def named(raw,names):
    lower=raw.lower();return next((s for s in names if s.lower().encode() in lower),None)


def summarize(lines,roles,pid):
    pid=str(pid).encode();bytid={str(t).encode():role for t,role in roles.items()}
    if 'Unity main' not in bytid.values():raise ValueError('No matching Unity main thread')
    state={t:dict(stack=[],completed={},switches=0) for t in bytid};first=last=None
    for line in lines:
        m=LINE.search(line)
        if not m:continue
        tid,t,event,msg=m.groups();t=float(t);first=t if first is None else first;last=t
        if event in (b'tracing_mark_write',b'print') and tid in bytid:
            s=state[tid]
            if msg.startswith(b'B|'+pid+b'|'):
                s['stack'].append((named(msg.split(b'|',2)[2],SCOPES),t))
            elif (msg==b'E' or msg.startswith(b'E|'+pid)) and s['stack']:
                name,_=s['stack'].pop()
                if name:s['completed'][name]=s['completed'].get(name,0)+1
        elif event==b'sched_switch':
            a=re.search(rb'\bprev_pid=(\d+)\b.*?\bprev_state=([A-Z+|]+)\s',msg)
            b=re.search(rb'\bnext_pid=(\d+)\b',msg)
            if a and a[1] in bytid:
                s=state[a[1]];s.update(lastOut=t,lastState=a[2].decode(),switches=s['switches']+1)
            if b and b[1] in bytid:state[b[1]]['lastIn']=t
        elif event==b'sched_blocked_reason':
            a=re.search(rb'\bpid=(\d+)\b',msg)
            if a and a[1] in bytid:state[a[1]]['lastReportedWait']=named(msg,WAITS) or 'other'
    if first is None or last is None or last<=first:raise ValueError('No trace interval')
    rows={}
    for tid,s in state.items():
        row=dict(switches=s['switches'],completed=s['completed'],openAtEnd=[dict(scope=n,ms=round(1000*(last-t))) for n,t in s['stack'] if n][-8:])
        if 'lastOut' in s and s['lastOut']>=s.get('lastIn',-1):row.update(lastState=s['lastState'],lastOffCpuMs=round(1000*(last-s['lastOut'])))
        if 'lastReportedWait' in s:row['lastReportedWait']=s['lastReportedWait']
        rows[bytid[tid]]=row
    return dict(traceSeconds=round(last-first,3),threads=rows)
