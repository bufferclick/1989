"""Small offline reference writer for this guide. Python 3.11+ standard library."""
import hashlib, io, json, re, stat, struct, sys, uuid, zipfile
from pathlib import Path

BASE = 'app.buffer.n1989.grannylegacy.modded'
ROOMS = ['basement', 'living-room', 'bedroom', 'middle-floor']
FACTORS = {'game/clock.json': ('scale', (.5,1,2,4)),
           'player/intro.json': ('scale', (20,)),
           'world/gravity.json': ('multiplier', (.5,1,1.5,2))}

def need(condition, message):
    if not condition: raise ValueError(message)

def line(s, limit):
    return type(s) is str and bool(s) and s == s.strip() and len(s.encode()) <= limit and all(ord(c) >= 32 and ord(c) != 127 for c in s)

def check(path, data, edition):
    slot = path.removeprefix('overlay/')
    need(slot != path, 'Payload outside overlay/: '+path)
    if slot in ('app/icon.png','library/icon.png'):
        need(slot != 'library/icon.png' or edition in ('26.15','26.16','26.17'), 'Library artwork requires 26.15')
        need(24 <= len(data) <= 320*1024 and data.startswith(b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR') and struct.unpack('>II',data[16:24]) == (256,256), 'Use a real 256 x 256 still PNG; the player checks decoding')
        return
    need(0 < len(data) <= 1024, 'Text/JSON must fit 1024 bytes: '+path)
    text = data.decode('utf-8')
    if slot == 'menu/subtitle.txt':
        t = text.removesuffix('\n').removesuffix('\r')
        need(line(t,32) and t.isascii() and '<' not in t and '>' not in t, 'Invalid subtitle'); return
    v = json.loads(text)
    need(type(v) is dict, 'Expected a JSON object: '+path)
    if slot in FACTORS:
        k, allowed = FACTORS[slot]; need(set(v)=={k} and type(v[k]) in (int,float) and v[k] in allowed, 'Invalid '+slot)
    elif slot in ('hud/performance.json','start/credits.json'):
        k = 'enabled' if slot.startswith('hud/') else 'skip'; need(set(v)=={k} and v[k] is True, k+' must be true')
    elif slot == 'player/wake.json': need(v=={'speed':10} and type(v['speed']) is int, 'Wake expects integer 10')
    elif slot == 'options/granny-spawn.json': need(edition in ('26.15','26.16','26.17') and v=={'rooms':ROOMS}, 'Four fixed rooms require 26.15')
    elif slot == 'graphics/render-budget.json': need(edition=='26.17' and v=={'profile':'mobile'}, 'Mobile profile requires 26.17')
    elif slot == 'visuals/saturation.json': need(set(v)=={'multiplier'} and type(v['multiplier']) in (int,float) and 0<=v['multiplier']<=3, 'Invalid saturation')
    elif slot == 'ui/menu.json':
        need(set(v)=={'title','buttons'} and line(v['title'],48) and type(v['buttons']) is list and 1<=len(v['buttons'])<=6, 'Invalid menu')
        for b in v['buttons']:
            need(type(b) is dict and line(b.get('label'),48),'Invalid button')
            op=b.get('action'); x=b.get('value')
            if op=='toggleStats': need(set(b)=={'label','action'},'No value for toggleStats')
            else: need(set(b)=={'label','action','value'} and ((op=='addGold' and type(x) is int and 1<=x<=1000) or (op=='setSaturation' and type(x) in (int,float) and 0<=x<=3)), 'Unknown action or invalid value')
    elif slot == 'app/export.json':
        need(set(v)=={'apkName','appName','bundleId'} and all(type(x) is str for x in v.values()) and line(v['appName'],64),'Invalid branding')
        n,b=v['apkName'],v['bundleId'];need(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _.\-]{0,55}\.apk',n) and '..' not in n and not re.fullmatch('con|prn|aux|nul|com[1-9]|lpt[1-9]',n.partition('.')[0].rstrip(),re.I),'Invalid APK filename')
        need(b==BASE or (len(b)<=96 and re.fullmatch(r'app\.buffer\.n1989\.mods(?:\.[a-z][a-z0-9_]{0,30}){1,4}',b)),'Invalid package ID')
    else: raise ValueError('No supported effect for '+path)

def build(edition, folder, output):
    need(edition in ('26.14','26.15','26.16','26.17'),'Choose a documented contract: 26.14, 26.15, 26.16 or 26.17')
    raw, dst = Path(folder), Path(output)
    need(not raw.is_symlink() and raw.is_dir(), 'Expected a source folder'); root = raw.resolve()
    need(not dst.is_symlink() and not dst.exists() and dst.suffix=='.roto' and not dst.resolve().is_relative_to(root), 'Use a new .roto outside the source folder')
    meta=root/'roto.json'; need(not meta.is_symlink() and meta.is_file() and meta.stat().st_size<=8192,'Missing or oversized roto.json')
    m=json.loads(meta.read_text(encoding='utf-8')); keys={'id','title','creator','version','target'}
    need(isinstance(m,dict) and set(m) in (keys,keys|{'bundleUuid'}) and all(line(m[k],96) for k in keys),'Invalid mod metadata')
    need(re.fullmatch(r'[a-z][a-z0-9]*(?:[.-][a-z0-9]+){1,6}',m['id']) and len(m['id'])<=64 and re.fullmatch(r'[0-9]{1,4}(?:\.[0-9]{1,4}){1,2}',m['version']) and m['target']=='granny-legacy-android','Invalid id, target or version')
    family=m.get('bundleUuid',str(uuid.uuid4())); need(isinstance(family,str) and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',family),'Expected a lowercase UUIDv4')
    parts={}
    for p in sorted(root.rglob('*')):
        st=p.lstat(); need(not p.is_symlink() and not getattr(st,'st_file_attributes',0)&1024,'No links or reparse points')
        if p==meta or p.is_dir(): continue
        need(stat.S_ISREG(st.st_mode) and 0<st.st_size<=320*1024 and len(parts)<64,'Invalid input')
        name=p.relative_to(root).as_posix(); data=p.read_bytes(); check(name,data,edition); parts[name]=data
    need(set(parts)-{'overlay/library/icon.png'},'A mod needs a game effect, not just library art')
    sha=lambda data: hashlib.sha256(data).hexdigest()
    rows=[dict(path=n,bytes=len(d),sha256=sha(d)) for n,d in sorted(parts.items())]
    compact=lambda x: json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
    manifest=compact(dict(schema=1,files=rows,**{k:m[k] for k in keys})); comment=('1989.bundle/1:'+family).encode('ascii')
    payload={'manifest.json':manifest,**dict(sorted(parts.items()))}; buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',allowZip64=False) as z:
        z.comment=comment
        for n,d in payload.items():
            i=zipfile.ZipInfo(n,(1989,1,1,0,0,0)); i.create_system=3; i.external_attr=0o100644<<16
            z.writestr(i,d,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    with zipfile.ZipFile(buf) as z:
        need(z.comment==comment and z.namelist()==list(payload) and all(z.read(n)==d for n,d in payload.items()),'Archive read-back failed')
    if 'bundleUuid' not in m: meta.write_text(json.dumps(dict(m,bundleUuid=family),indent=2)+'\n',encoding='utf-8')
    with dst.open('xb') as f: f.write(buf.getvalue())
    print(dst.name, len(buf.getvalue()), sha(buf.getvalue()), 'archive verified; gameplay not tested')

if __name__=='__main__':
    if len(sys.argv)!=4: sys.exit('Usage: python author.py PLAYER SOURCE NEW.roto')
    try: build(*sys.argv[1:])
    except (OSError,ValueError,TypeError,KeyError) as error: sys.exit(str(error))
