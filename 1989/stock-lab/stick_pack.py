"""Build/read a narrow, data-only ROTO 1 profile for the stock-lab UI driver.

This is NOT a loader in Granny. A pack can supply a stick position, never commands,
coordinates of other controls, paths to write, an APK, or arbitrary UI actions.
"""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import stat
import tempfile
import zipfile

ENTRY = 'overlay/hud/stick-tap.json'
TARGET = 'granny-legacy-android'
HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode(data):
    def unique(items):
        result = dict(items)
        require(len(items) == len(result), 'Duplicate JSON property')
        return result
    return json.loads(data.decode('utf-8', errors='strict'), object_pairs_hook=unique)


def coordinates(data):
    require(0 < len(data) <= 384, 'Invalid profile length')
    obj = decode(data)
    require(isinstance(obj, dict) and set(obj) == {'type', 'reference', 'tap'} and obj['type'] == 'stock-lab/stick-tap-v1', 'Unknown profile schema')
    require(obj['reference'] == [1440, 720] and all(type(x) is int for x in obj['reference']), 'Unsupported reference viewport')
    xy = obj['tap']
    require(isinstance(xy, list) and len(xy) == 2 and all(type(x) is int for x in xy), 'Expected two integer coordinates')
    require(270 <= xy[0] <= 670 and 365 <= xy[1] <= 550, 'Outside the reviewed non-button editor area')
    return tuple(xy)


def profile(path):
    """Parse in memory; no archive member is ever extracted to a path."""
    if path.suffix == '.json':  # retain replay of the earlier raw-profile control
        require(not path.is_symlink() and 0 < path.stat().st_size <= 384, 'Invalid raw profile')
        raw = path.read_bytes()
        return {'container': 'lab JSON', 'tap': list(coordinates(raw)), 'payloadSha256': sha256(raw).hexdigest()}
    require(path.suffix == '.roto' and not path.is_symlink() and 0 < path.stat().st_size <= 8192, 'Expected a small lab .roto')
    with zipfile.ZipFile(path) as z:
        require(sorted(z.namelist()) == sorted(('manifest.json', ENTRY)), 'Expected exactly a manifest and one stick profile')
        def read(name, limit):
            e = z.getinfo(name)
            require(not e.is_dir() and not (e.flag_bits & 1) and stat.S_IFMT(e.external_attr >> 16) in (0, stat.S_IFREG), 'Not a plain data entry')
            require(e.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) and 0 < e.file_size <= limit, 'Entry outside read budget')
            with z.open(e) as stream:
                data = stream.read(limit + 1)
            require(len(data) == e.file_size, 'Invalid member length')
            return data
        m = decode(read('manifest.json', 2048))
        require(isinstance(m, dict) and set(m) == {'id','title','creator','version','target','schema','files'}, 'Unexpected manifest')
        require(type(m['schema']) is int and m['schema'] == 1 and m['target'] == TARGET, 'Wrong pack schema/target')
        for k in ('id','title','creator','version'):
            v=m[k]
            require(isinstance(v,str) and v == v.strip() and 0<len(v.encode('utf8'))<=96 and v.isprintable(), 'Invalid pack '+k)
        require(len(m['id'])<=64 and re.fullmatch(r'[a-z][a-z0-9]*(?:[.-][a-z0-9]+){1,6}', m['id']) and re.fullmatch(r'[0-9]{1,4}(?:\.[0-9]{1,4}){1,2}',m['version']), 'Invalid pack identity')
        raw = read(ENTRY, 384);digest = sha256(raw).hexdigest()
        require(m['files'] == [{'bytes':len(raw),'path':ENTRY,'sha256':digest}] and type(m['files'][0]['bytes']) is int, 'Invalid declared payload')
        return {'container':'ROTO 1','packId':m['id'],'entry':ENTRY,'payloadBytes':len(raw),
                'payloadSha256':digest,'tap':list(coordinates(raw))}


def build(path, out, pack_id, title):
    """Use the existing ROTO 1 compiler; do not give the game a new archive format."""
    require(path.suffix == '.json' and out.suffix == '.roto' and not out.exists() and not out.is_symlink(), 'Choose a JSON source and a new .roto output')
    profile(path)
    module=importlib.util.spec_from_file_location('stock_lab_roto_compiler', HERE.parents[1]/'1989roto/tools/compiler.py')
    compiler=importlib.util.module_from_spec(module);module.loader.exec_module(compiler)
    with tempfile.TemporaryDirectory() as td:
        src=Path(td)/'source';payload=src/ENTRY;payload.parent.mkdir(parents=True)
        payload.write_bytes(path.read_bytes())
        (src/'roto.json').write_text(json.dumps({'id':pack_id,'title':title,'creator':'Buffer','version':'1.0','target':TARGET}),encoding='utf-8')
        compiler.make(src,out)
    return profile(out)


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__);sub=cli.add_subparsers(dest='cmd',required=True)
    inspect=sub.add_parser('inspect');inspect.add_argument('pack',type=Path)
    gen=sub.add_parser('build');gen.add_argument('source',type=Path);gen.add_argument('output',type=Path);gen.add_argument('--id',required=True);gen.add_argument('--title',required=True)
    args=cli.parse_args();result=profile(args.pack) if args.cmd=='inspect' else build(args.source,args.output,args.id,args.title)
    print(json.dumps(result,indent=2))
