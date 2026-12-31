"""Local project settings for the 1989 Mod Studio consumer. Only canonical payloads enter a .roto."""
import io
import json
import os
import re
import stat
import tempfile
from pathlib import Path

import compiler

DEFAULT_ID = 'app.buffer.n1989.grannylegacy.modded'
PACKAGE = re.compile(r'app\.buffer\.n1989\.mods(?:\.[a-z][a-z0-9_]{0,30}){1,4}')
TITLE, WAKE, EXPORT, ICON = 'overlay/menu/subtitle.txt','overlay/player/wake.json','overlay/app/export.json','overlay/app/icon.png'
CLOCK, GRAVITY, INTRO = 'overlay/game/clock.json', 'overlay/world/gravity.json', 'overlay/player/intro.json'
WORLD = {CLOCK: ('scale',(0.5,1,2,4)), GRAVITY: ('multiplier',(0.5,1,1.5,2)), INTRO: ('scale',(20,))}
TEXTURES = 'overlay/actors/granny-visual.json'
TOUCH = {'overlay/controls/button-drag.json':'button-owns-drag','overlay/controls/dynamic-stick.json':'relative-stick'}
BETTER = 'overlay/controls/editor.json'
OPTIMIZED = 'overlay/graphics/render-budget.json'
STATS = 'overlay/hud/performance.json'
SATURATION = 'overlay/visuals/saturation.json'
MENU = 'overlay/ui/menu.json'
START_CREDITS = "overlay/start/credits.json"
ROOM_SELECTOR = 'overlay/options/granny-spawn.json'
ROOMS = ['basement','living-room','bedroom','middle-floor']
LIBRARY_ICON = 'overlay/library/icon.png'  # presentation only; never a launcher or a winning game slot
MUSIC = 'overlay/audio/music.json'
UNLOCK = 'overlay/inventory/unlock.json'
SLOTS = {*TOUCH,MUSIC,UNLOCK,TEXTURES,BETTER,OPTIMIZED,ROOM_SELECTOR,LIBRARY_ICON,START_CREDITS,TITLE,WAKE,EXPORT,ICON,STATS,SATURATION,MENU,*WORLD}

def new():
    bundle=compiler.new_bundle()
    return dict(schema=1, bundleUuid=bundle, modId='local.'+bundle.replace('-',''), creator='Buffer', version='1.0', apkName='MyCoolMod.apk', appName='', bundleId=DEFAULT_ID, iconFile='', modFolder='', addWake=False, subtitle='')

def new_editor():
    p=new();p.pop('addWake');p.pop('subtitle');p.update(schema=2,modTitle='My mod');return p

def package(v):
    if not (v==DEFAULT_ID or len(v)<=96 and PACKAGE.fullmatch(v)):
        raise ValueError('Bundle ID: use the Studio default or app.buffer.n1989.mods.yourname (lowercase).')

def branding(app,apk,bundle):
    package(bundle)
    if not app or app.strip()!=app or len(app.encode())>64 or any(ord(c)<32 or ord(c)==127 for c in app):raise ValueError('App name must be one trimmed line, up to 64 UTF-8 bytes.')
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9 _.\-]{0,55}\.apk',apk) or '..' in apk or re.fullmatch('con|prn|aux|nul|com[1-9]|lpt[1-9]',apk.partition('.')[0].rstrip(),re.I):raise ValueError('APK name: use a simple filename such as MyCoolMod.apk.')
    return dict(apkName=apk,appName=app,bundleId=bundle)

def regular(p):
    st=p.lstat()
    if p.is_symlink() or getattr(st,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024):raise ValueError('Links are not project inputs.')
    return st

def image(b,resize):
    try:from PIL import Image,ImageOps
    except ImportError as e:raise ValueError('The source editor needs Pillow for icons. The Windows download includes it.') from e
    with Image.open(io.BytesIO(b)) as im:
        if im.format not in ({'PNG','JPEG','WEBP'} if resize else {'PNG'}) or max(im.size)>8192 or im.width*im.height>16_777_216 or getattr(im,'n_frames',1)!=1:raise ValueError('Choose a still PNG, JPG or WebP up to 16 megapixels.')
        if not resize:
            if im.size!=(256,256) or len(b)>320*1024:raise ValueError('Pack icon must be a 256 × 256 PNG up to 320 KiB.')
            im.load();return b
        tile=ImageOps.exif_transpose(im).convert('RGBA');tile.thumbnail((256,256),Image.Resampling.LANCZOS)
        icon=Image.new('RGBA',(256,256));icon.paste(tile,((256-tile.width)//2,(256-tile.height)//2));out=io.BytesIO();icon.save(out,'PNG');return out.getvalue()

def menu(v):
    def label(s):return isinstance(s,str) and bool(s) and s.strip()==s and len(s.encode())<=48 and all(ord(c)>=32 and ord(c)!=127 for c in s)
    if not isinstance(v,dict) or v.keys()!={'title','buttons'} or not label(v['title']) or not isinstance(v['buttons'],list) or not 1<=len(v['buttons'])<=6:raise ValueError('A menu needs a title and 1–6 labelled buttons.')
    for b in v['buttons']:
        if not isinstance(b,dict) or not label(b.get('label')):raise ValueError('Invalid button label.')
        op=b.get('action');x=b.get('value')
        if op=='toggleStats' and b.keys()=={'label','action'}:continue
        if b.keys()=={'label','action','value'} and (op=='addGold' and type(x)==int and 1<=x<=1000 or op=='setSaturation' and type(x) in (int,float) and 0<=x<=3):continue
        raise ValueError('Invalid menu action/value. Use addGold, setSaturation or toggleStats.')

def check_slots(parts):
    if set(parts)=={LIBRARY_ICON}:raise ValueError("Library artwork alone is not a game mod.")
    for key,b in parts.items():
        if key not in SLOTS:raise ValueError('Mod Studio cannot apply '+key+'. No mod file was built.')
        if key in (ICON,LIBRARY_ICON):image(b,False);continue
        if not 1<=len(b)<=1024:raise ValueError('Text/JSON slot exceeds 1 KiB: '+key)
        if key==TITLE:
            t=b.decode('ascii').removesuffix('\n').removesuffix('\r')
            if not 1<=len(t)<=32 or t.strip()!=t or not all(32<=ord(c)<=126 and c not in '<>' for c in t):raise ValueError('Subtitle: one trimmed line of 1–32 plain ASCII characters, without < or >.')
        elif key==SATURATION:
            v=json.loads(b.decode());x=v.get('multiplier') if isinstance(v,dict) else None
            if type(x) not in (float,int) or v.keys()!={'multiplier'} or not 0<=x<=3:raise ValueError('Saturation multiplier must be between 0 and 3 (2 doubles saturation).')
        elif key==MENU:
            menu(json.loads(b.decode()))
        elif key in (MUSIC,UNLOCK):
            expected={'tracks':'stock-music'} if key==MUSIC else {'inventory':'local-coin-shop'}
            if json.loads(b.decode())!=expected:raise ValueError('Use the built-in music or local inventory profile.')
        elif key==TEXTURES:
            if json.loads(b.decode())!={'profile':'living-granny'}:raise ValueError('Use the living Granny visual profile.')
        elif key in TOUCH:
            if json.loads(b.decode())!={'mode':TOUCH[key]}:raise ValueError('Unsupported gameplay touch mode.')
        elif key==BETTER:
            if json.loads(b.decode())!={'editor':'better-controls'}:raise ValueError('Use the built-in Better Controls editor.')
        elif key==OPTIMIZED:
            if json.loads(b.decode())!={'profile':'mobile'}:raise ValueError('Use the built-in mobile render budget.')
        elif key==ROOM_SELECTOR:
            if json.loads(b.decode()) != {'rooms': ROOMS}:raise ValueError('Use exactly the four supported Granny spawn rooms in stop order.')
        elif key==START_CREDITS:
            v=json.loads(b.decode())
            if not isinstance(v,dict) or v.get('skip') is not True or (set(v)!={'skip'} and v!={'skip':True,'presentation':'loading-until-title'}):raise ValueError('Use skip: true, optionally with the built-in loading-until-title presentation.')
        elif key==STATS:
            v=json.loads(b.decode())
            if not isinstance(v,dict) or set(v)!={'enabled'} or v['enabled'] is not True:raise ValueError('Performance Stats expects {"enabled":true}.')
        elif key==WAKE:
            v=json.loads(b.decode());
            if v!={'speed':10} or type(v['speed'])!=int:raise ValueError('Wake slot accepts exactly {"speed":10}.')
        elif key in WORLD:
            prop,allowed=WORLD[key];v=json.loads(b.decode())
            if not isinstance(v,dict) or set(v)!={prop} or type(v[prop]) not in (int,float) or v[prop] not in allowed:raise ValueError(f'{key}: expected {prop} in {allowed}.')
        elif key==EXPORT:
            v=json.loads(b.decode());
            if not isinstance(v,dict) or v.keys()!={'apkName','appName','bundleId'} or not all(isinstance(i,str) for i in v.values()):raise ValueError('Invalid app export settings.')
            branding(v['appName'],v['apkName'],v['bundleId'])

def source(folder):
    if not folder:raise ValueError('Choose a mod folder first. An empty project folder works too.')
    path=Path(folder);regular(path)
    if not path.is_dir():raise ValueError('The mod folder is not a directory.')
    if not any(path.iterdir()):return None,{}
    # Folder is an explicit code-free author source, not a workspace to package recursively.
    if not (path/'overlay').is_dir():raise ValueError('Choose an empty folder or the source folder containing overlay/.')
    m=compiler.read_meta(path) if (path/'roto.json').exists() else None
    parts=dict(compiler.read_parts(path));check_slots(parts);return m,parts

def seed(folder):
    m,parts=source(folder);s={'modFolder':str(Path(folder).resolve()),'addWake':WAKE in parts,'subtitle':parts.get(TITLE,b'').decode().rstrip('\r\n'),'iconFile':''}
    if m and 'bundleUuid' in m:s['bundleUuid']=m['bundleUuid']
    if m:s.update(modId=m['id'],creator=m['creator'],version=m['version'])
    if EXPORT in parts:s.update(json.loads(parts[EXPORT]))
    return s

def seed_editor(folder, base=None):
    original,parts=source(folder);p=dict(base) if base else new_editor();p['modFolder']=str(Path(folder).resolve())
    if original and 'bundleUuid' in original:p['bundleUuid']=original['bundleUuid']
    if original:p.update(modId=original['id'],modTitle=original['title'],creator=original['creator'],version=original['version'])
    if EXPORT in parts:p.update(json.loads(parts[EXPORT]))
    return p

def validate(p):
    if not isinstance(p,dict) or type(p.get('schema'))!=int or p['schema'] not in (1,2):raise ValueError('Not a supported .1989project.')
    legacy=p['schema']==1; keys=new() if legacy else new_editor()
    if p.keys()!=keys.keys() or any(not isinstance(p[k],str) for k in keys if k not in {'schema','addWake'}) or (legacy and type(p['addWake'])!=bool):raise ValueError('Invalid project fields.')
    brand=branding(p['appName'] or 'Granny: Legacy',p['apkName'],p['bundleId']);meta=dict(bundleUuid=p['bundleUuid'],title=(p['appName'] or p['modId']) if legacy else p['modTitle'],creator=p['creator'],version=p['version'],id=p['modId'],target='granny-legacy-android');compiler.validate_meta(meta)
    if legacy and p['subtitle']:check_slots({TITLE:p['subtitle'].encode()})
    return brand,meta

def build(p,output):
    brand,meta=validate(p);original,parts=source(p['modFolder']);legacy=p['schema']==1
    if legacy and not p['appName'] and original:meta['title']=original['title']
    output=compiler.checked_output(Path(p['modFolder']).resolve(),output)
    # A world-only mod should not override another mod's branding when stacked.
    if legacy or EXPORT in parts or not parts or p['appName'] or p['bundleId']!=DEFAULT_ID or p['apkName']!=new()['apkName']:
        parts[EXPORT]=(json.dumps(brand,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    # Old .1989project files carry two explicit overrides. New projects use authored folder data verbatim.
    if legacy:
        if p['addWake']:parts[WAKE]=b'{"speed":10}\n'
        else:parts.pop(WAKE,None)
        if p['subtitle']:parts[TITLE]=(p['subtitle']+'\n').encode('ascii')
        else:parts.pop(TITLE,None)
    if p['iconFile']:
        f=Path(p['iconFile']);st=regular(f)
        if not f.is_file() or st.st_size>16*1024**2:raise ValueError('Choose a local image no larger than 16 MiB.')
        with f.open('rb') as h:b=h.read(16*1024**2+1)
        if len(b)>16*1024**2:raise ValueError('Image exceeds 16 MiB.')
        parts[ICON]=image(b,True)
    else:parts.pop(ICON,None)  # No image selected means retain the original game icon.
    if not parts:parts[EXPORT]=(json.dumps(brand,sort_keys=True,separators=(',',':'))+'\n').encode()
    check_slots(parts);return compiler.write_archive(output,meta,parts.items())

def load(filename):
    path=Path(filename)
    if regular(path).st_size>32768:raise ValueError('Project file is too large.')
    p=json.loads(path.read_text(encoding='utf-8'))
    migrate=isinstance(p,dict) and 'bundleUuid' not in p
    if migrate:
        folder=path.parent/p.get('modFolder','');meta=compiler.read_meta(folder) if (folder/'roto.json').is_file() else {}
        p['bundleUuid']=meta.get('bundleUuid') or compiler.new_bundle()
    validate(p)
    for k in ('iconFile','modFolder'):
        if p[k]:p[k]=os.path.abspath(path.parent/p[k])
    if migrate:
        # One-time upgrade, atomically and only after validating every old field. A
        # read-only original must be copied first; do not silently mint new IDs per build.
        save(p,path)
    return p

def save(p,filename):
    validate(p);dst=Path(filename)
    if dst.suffix!='.1989project' or dst.is_symlink() or (p['modFolder'] and dst.resolve().is_relative_to(Path(p['modFolder']).resolve())):raise ValueError('Save the .1989project outside the chosen mod folder.')
    obj=dict(p)
    for k in ('iconFile','modFolder'):
        if p[k]:
            full=Path(p[k]).absolute()
            try:obj[k]=os.path.relpath(full,dst.parent.absolute())
            except ValueError:obj[k]=str(full)  # Different Windows drive
    with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=dst.parent,delete=False) as f:tmp=Path(f.name)
    try:tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(tmp,dst)
    finally:tmp.unlink(missing_ok=True)
