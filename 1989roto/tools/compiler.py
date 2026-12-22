"""1989 / ROTO 1. Build deterministic, data-only packages. No game or code execution."""

import argparse
import hashlib
import json
import os
import re
import stat
import tempfile
import zipfile
from pathlib import Path

LIMIT = 4 * 1024**2
TOTAL = 16 * 1024**2
SEG = r"[a-z0-9][a-z0-9_-]{0,47}"
PATH = re.compile(rf"overlay/(?:{SEG}/){{0,5}}{SEG}\.(?:png|json|txt)")
ID = re.compile(r"[a-z][a-z0-9]*(?:[.-][a-z0-9]+){1,6}")


def make(source, output):
    source = Path(source).resolve()
    output = Path(output).resolve()
    if output.suffix != '.roto' or output.is_relative_to(source) or output.exists():
        raise ValueError('Choose a new .roto file outside the source folder.')
    spec = source / 'roto.json'
    if spec.is_symlink() or spec.stat().st_size > 8192:
        raise ValueError('Invalid author manifest.')
    meta = json.loads(spec.read_text(encoding='utf-8'))
    if set(meta) != {'id', 'title', 'creator', 'version', 'target'}:
        raise ValueError('roto.json requires exactly id, title, creator, version and target.')
    if any(not isinstance(v, str) or not v.strip() or v != v.strip() or len(v.encode()) > 96 or any(ord(c) < 32 or ord(c) == 127 for c in v) for v in meta.values()):
        raise ValueError('Manifest values must be short, non-empty single-line strings.')
    if not ID.fullmatch(meta['id']) or len(meta['id']) > 64 or not re.fullmatch(r'[0-9]{1,4}(?:\.[0-9]{1,4}){1,2}',meta['version']) or meta['target'] != 'granny-legacy-android':
        raise ValueError('Invalid id, version or target. See roto-mod-instructions.readme.')
    if not (source/'overlay').is_dir() or (source/'overlay').is_symlink():
        raise ValueError('Expected a real overlay/ directory.')
    parts = []; total = 0
    for p in sorted(source.rglob('*')):
        rel = p.relative_to(source).as_posix()
        if p.is_symlink() or (getattr(p.lstat(), 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 1024)):
            raise ValueError('Links and reparse points are not supported.')
        if rel == 'roto.json' or p.is_dir(): continue
        if not p.is_file() or not PATH.fullmatch(rel) or p.stat().st_size > LIMIT or len(parts) >= 64:
            raise ValueError(f'Unsupported or oversized input: {rel}')
        with p.open('rb') as f: data = f.read(LIMIT+1)
        total += len(data)
        if not data or len(data)>LIMIT or total>TOTAL: raise ValueError('Overlay exceeds size limits or is empty.')
        if rel.endswith('.png') and not data.startswith(b'\x89PNG\r\n\x1a\n'): raise ValueError('Bad PNG signature: '+rel)
        if rel.endswith('.txt'): data.decode('utf8')
        if rel.endswith('.json') and not isinstance(json.loads(data.decode('utf8')), (dict,list)): raise ValueError('JSON payload must be an object or list.')
        parts.append((rel,data))
    if not parts: raise ValueError('No overlay files found.')
    rows = [dict(path=p, bytes=len(b), sha256=hashlib.sha256(b).hexdigest()) for p,b in parts]
    manifest=json.dumps(dict(schema=1, **meta, files=rows),sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
    fd,tmp=tempfile.mkstemp(dir=output.parent,suffix='.partial');os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',allowZip64=False) as z:
            for name,data in [('manifest.json',manifest),*parts]:
                info=zipfile.ZipInfo(name,(1989,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16
                z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
        # Do not replace an existing user's package.
        with output.open('xb') as dst, open(tmp,'rb') as src:
            try:
                import shutil
                shutil.copyfileobj(src,dst)
            except BaseException:
                dst.close();output.unlink(missing_ok=True);raise
    finally: os.unlink(tmp)
    return len(parts)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source',nargs='?');ap.add_argument('output',nargs='?');a=ap.parse_args()
    if a.source and a.output: print(f'{make(a.source,a.output)} files compiled.');return
    if a.source or a.output: ap.error('Supply both source and output, or neither for the folder picker.')
    import tkinter as tk
    from tkinter import filedialog,messagebox
    root=tk.Tk();root.withdraw()
    source=filedialog.askdirectory(title='1989 by Buffer / Select ROTO source folder')
    if not source: return
    output=filedialog.asksaveasfilename(title='Save new ROTO package',defaultextension='.roto',initialfile=Path(source).name+'.roto',filetypes=[('ROTO package','*.roto')])
    if not output: return
    try: count=make(source,output);messagebox.showinfo('1989', f'Compiled {count} files.\n{output}')
    except Exception as exc: messagebox.showerror('1989 / Could not compile',str(exc))

if __name__=='__main__': main()
