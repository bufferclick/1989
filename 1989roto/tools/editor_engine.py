"""Bounded, offline worker for the Electron main process. No network and no native game code."""
import base64,json,sys
from pathlib import Path
import projects


def dispatch(req):
    op=req['action']
    if op=='new':return projects.new_editor()
    if op=='folder':return projects.seed_editor(req['path'],req.get('project'))
    if op=='open':return projects.load(req['path'])
    if op=='save':projects.save(req['project'],req['path']);return None
    if op=='build':return projects.build(req['project'],req['path'])
    if op=='thumbnail':
        f=Path(req['path']);stat=projects.regular(f)
        if not f.is_file() or stat.st_size>16*1024**2:raise ValueError('Choose a still image smaller than 16 MiB.')
        return 'data:image/png;base64,'+base64.b64encode(projects.image(f.read_bytes(),True)).decode('ascii')
    raise ValueError('Unknown project action.')

if __name__=='__main__':
    try:
        b=sys.stdin.buffer.read(65537)
        if len(b)>65536:raise ValueError('Project request is too large.')
        result={'value':dispatch(json.loads(b))}
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:result={'error':str(exc)[:400]}
    print(json.dumps(result,ensure_ascii=True,separators=(',',':')))
