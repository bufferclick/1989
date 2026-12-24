"""1989 / ROTO 1. Build deterministic, data-only packages. No game or code execution."""

import argparse
import hashlib
import json
import os
import re
import stat
import tempfile
import uuid
import zipfile
from pathlib import Path

LIMIT = 4 * 1024**2
TOTAL = 16 * 1024**2
SEG = r"[a-z0-9][a-z0-9_-]{0,47}"
PATH = re.compile(rf"overlay/(?:{SEG}/){{0,5}}{SEG}\.(?:png|json|txt)")
ID = re.compile(r"[a-z][a-z0-9]*(?:[.-][a-z0-9]+){1,6}")


def checked_output(source, output):
    output = Path(output)
    if output.is_symlink(): raise ValueError('A link is not an output file.')
    output = output.resolve()
    if output.suffix != '.roto' or output.is_relative_to(source) or output.exists():
        raise ValueError('Choose a new .roto file outside the mod folder.')
    return output


BUNDLE = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}')
BUNDLE_PREFIX = '1989.bundle/1:'


def new_bundle():
    return str(uuid.uuid4())


def validate_meta(meta):
    if 'bundleUuid' in meta and (not isinstance(meta['bundleUuid'], str) or not BUNDLE.fullmatch(meta['bundleUuid'])):
        raise ValueError('Invalid generated mod bundle UUID.')
    if set(meta) - {'bundleUuid'} != {'id', 'title', 'creator', 'version', 'target'}:
        raise ValueError('roto.json requires exactly id, title, creator, version and target.')
    if any(not isinstance(v, str) or not v.strip() or v != v.strip() or len(v.encode()) > 96 or any(ord(c) < 32 or ord(c) == 127 for c in v) for v in meta.values()):
        raise ValueError('Manifest values must be short, non-empty single-line strings.')
    if not ID.fullmatch(meta['id']) or len(meta['id']) > 64 or not re.fullmatch(r'[0-9]{1,4}(?:\.[0-9]{1,4}){1,2}',meta['version']) or meta['target'] != 'granny-legacy-android':
        raise ValueError('Invalid id, version or target. See roto-mod-instructions.readme.')


def read_parts(source):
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
    return parts


def read_meta(source):
    spec = source / 'roto.json'
    if spec.is_symlink() or not spec.is_file() or spec.stat().st_size > 8192:
        raise ValueError('Expected a small roto.json in the mod folder.')
    meta = json.loads(spec.read_text(encoding='utf-8')); validate_meta(meta); return meta


def make(source, output):
    source = Path(source).resolve(); output = checked_output(source, output)
    return write_archive(output, read_meta(source), read_parts(source))


def write_archive(output, meta, parts):
    validate_meta(meta)
    meta = dict(meta)
    bundle = meta.pop('bundleUuid', None)
    if not bundle:
        raise ValueError('Save a project or run compiler.py --init-id SOURCE once; keep that generated ID for updates.')
    parts = sorted(parts)
    rows = [dict(path=p, bytes=len(b), sha256=hashlib.sha256(b).hexdigest()) for p,b in parts]
    manifest=json.dumps(dict(schema=1, **meta, files=rows),sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
    fd,tmp=tempfile.mkstemp(dir=output.parent,suffix='.partial');os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',allowZip64=False) as z:
            z.comment = (BUNDLE_PREFIX + bundle).encode('ascii')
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
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--init-id', metavar='SOURCE', help='Assign a stable random bundle ID to a raw source folder (once).')
    ap.add_argument('--project', metavar='FILE', help='Build a saved Mod Studio project instead of a raw source folder.')
    ap.add_argument('paths', nargs='*', metavar='PATH'); args=ap.parse_args()
    try:
        if args.init_id and not args.project and not args.paths:
            root=Path(args.init_id);meta=read_meta(root);spec=root/'roto.json'
            if 'bundleUuid' not in meta:
                meta['bundleUuid']=new_bundle()
                with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=root,delete=False) as f:
                    path=Path(f.name);json.dump(meta,f,indent=2);f.write('\n')
                try:os.replace(path,spec)
                finally:path.unlink(missing_ok=True)
            print(meta['bundleUuid']);return
        if args.project and len(args.paths)==1:
            from projects import build, load
            count=build(load(args.project),args.paths[0])
        elif not args.project and len(args.paths)==2: count=make(*args.paths)
        else: ap.error('Use SOURCE NEW.roto or --project PROJECT NEW.roto. For the editor, open the Electron ROTO Compiler.')
        if os.sys.stdout is not None: print(f'{count} files compiled.')
    except (ValueError,OSError,RuntimeError) as exc:
        ap.exit(1,f'Could not compile: {exc}\n')

if __name__=='__main__': main()
