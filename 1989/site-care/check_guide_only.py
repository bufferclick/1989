"""Exercise only the files a reader can copy from the author guide, with no site packages
or checkout on the writer's import path. Independently check with the real compiler.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
EXPORT = ROOT / '1989roto/web/handbook/export.mjs'
TOOLS = ROOT / '1989roto/tools'


def check(guide, output=None):
    text = guide.read_text(encoding='utf-8') if guide else subprocess.check_output(['node',EXPORT],text=True,encoding='utf-8')
    from check_skin_handoff import check as owner_handoff
    owner_handoff(text)
    from check_development_examples import check as development
    development(text)
    from check_handbook_collection import check as authored
    authored(text)
    rows = re.findall(r'^BEGIN FILE: ([^\n]+)\n(.*?)^END FILE$', text, re.M | re.S)
    names = ['Practice/roto.json','Practice/overlay/ui/menu.json','author.py']
    assert [n for n,_ in rows] == names
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp); src=base/'Practice'; art=src/'overlay/library/icon.png'
        for name,body in rows:
            p=base/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(body.encode())
        def run(name='Practice.roto', edition='26.14', error=None):
            proc=subprocess.run([sys.executable,'-I','-S','author.py',edition,'Practice',name],cwd=base,capture_output=True,text=True,timeout=8)
            if error:
                assert proc.returncode and error in proc.stderr,(proc.returncode,proc.stderr)
                assert not (base/name).exists();return
            assert proc.returncode==0 and 'gameplay not tested' in proc.stdout,proc.stderr
            return (base/name).read_bytes()
        data=run();assert run('Second.roto')==data
        sys.path.insert(0,str(TOOLS))
        import compiler, projects
        compiler.make(src,base/'Reference.roto');assert (base/'Reference.roto').read_bytes()==data
        with zipfile.ZipFile(base/'Practice.roto') as pack:
            f=names[1].removeprefix('Practice/');manifest=json.loads(pack.read('manifest.json'))
            assert pack.comment==(compiler.BUNDLE_PREFIX+compiler.read_meta(src)['bundleUuid']).encode()
            assert pack.namelist()==['manifest.json',f] and manifest['creator']=='Your name'
            body=pack.read(f);projects.check_slots({f:body});assert json.loads(body)=={'title':'Practice','buttons':[{'label':'+25 gold','action':'addGold','value':25},{'label':'Frame meter','action':'toggleStats'}]}
            assert manifest['files']==[dict(path=f,bytes=len(body),sha256=hashlib.sha256(body).hexdigest())]
        if output:
            with output.open('xb') as file:file.write(data)
        menu=base/names[1];menu.write_text(json.dumps({'title':'Bad','buttons':[{'label':'Bad','action':'invented','value':1}]}));run('Bad.roto',error='Unknown action')
        menu.unlink();room=src/projects.ROOM_SELECTOR;room.parent.mkdir(parents=True);room.write_text(json.dumps({'rooms':projects.ROOMS}));run('Too-early.roto',error='require 26.15');run('Room.roto','26.15')
        room.write_text(json.dumps({'rooms':projects.ROOMS[::-1]}));run('Reversed.roto','26.15',error='Four fixed rooms')
        room.unlink();mobile=src/projects.OPTIMIZED;mobile.parent.mkdir(parents=True);mobile.write_text('{"profile":"mobile"}');run('Old-mobile.roto','26.16',error='requires 26.17');run('Mobile.roto','26.17')
    print('Copied guide only: stock Python built Practice, retained its UUID, matched the real compiler byte-for-byte, and refused invalid or incompatible requests.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--guide',type=Path);p.add_argument('--output',type=Path);a=p.parse_args();check(a.guide,a.output)
