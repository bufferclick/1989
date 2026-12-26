"""Restore one authored project and its compiler from the 1989 TXT, without executing either.
Usage: python -I -S restore_project.py 1989-guide.txt low-gravity new-directory
"""
import argparse
import base64
import hashlib
from pathlib import Path
import re


def restore(book, slug, output):
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',slug): raise ValueError('Expected a source folder name')
    if book.stat().st_size>4*1024*1024: raise ValueError('Unexpected guide size')
    data=book.read_bytes(); prefix=f'1989roto/mods-src/{slug}/'
    files={}; count=0
    for header in re.finditer(rb'^BEGIN (SOURCE|PACK ART): ([a-zA-Z0-9_./-]+) \(([0-9]{1,7}) (UTF-8 |PNG )bytes; sha256 ([a-f0-9]{64})\)\n',data,re.M):
        kind,path,n,encoding,digest=header.groups(); name=path.decode('ascii')
        if name=='1989roto/tools/compiler.py': dest='compiler.py'
        elif name.startswith(prefix):
            p=name[len(prefix):]
            if p!='roto.json' and not re.fullmatch(r'overlay/(?:[a-z0-9_-]+/){1,5}[a-z0-9_-]+\.(?:txt|json|png)',p): raise ValueError('Invalid source path')
            dest='mod/'+p
        else: continue
        size=int(n); start=header.end(); art=kind==b'PACK ART'
        if size>320*1024 or art!=(encoding==b'PNG ') or art!=name.endswith('.png'): raise ValueError('Invalid source type/size')
        end=start+(4*((size+2)//3) if art else size); raw=data[start:end]
        if not data.startswith(b'\nEND '+kind+b': '+path+b'\n',end): raise ValueError('Incomplete listing: '+name)
        if art: raw=base64.b64decode(raw,validate=True)
        if dest in files or len(raw)!=size or hashlib.sha256(raw).hexdigest()!=digest.decode(): raise ValueError('Duplicate or damaged listing: '+name)
        files[dest]=raw;count+=1
    if not {'compiler.py','mod/roto.json'}<=files.keys() or count<3: raise ValueError('No complete project with that name')
    output.mkdir(parents=False,exist_ok=False)
    for path,raw in files.items():
        f=output/path;f.parent.mkdir(parents=True,exist_ok=True)
        with f.open('xb') as w:w.write(raw)
    print(f'Restored {count} files. Inspect mod/roto.json and compiler.py. Nothing was executed or installed.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('book',type=Path);p.add_argument('slug');p.add_argument('output',type=Path)
    a=p.parse_args();restore(a.book,a.slug,a.output)
