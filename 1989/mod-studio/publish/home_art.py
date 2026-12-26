"""Read back row artwork on the actual candidate after retained_library.py. The
extra local fixture competes for the selector slot. Never sign it into a game.
"""
import hashlib
import io
import json
import re
import zipfile
from PIL import Image, ImageChops, ImageStat
from retained_library import PKG, ROOT, TMP, ui, verified
from upgrade_pair import pair
import compiler

ICON = 'overlay/library/icon.png'
ROOM = 'overlay/options/granny-spawn.json'
REPO = 'https://github.com/bufferclick/1989'


def crop_score(screen, art, bounds, density):
    l, t, _, b = bounds
    dp = lambda n: int(n*density/160+.5)
    size = dp(40)
    x, y = l+dp(1), (t+b-size)//2
    # Composite transparent corners onto the actual page colour just outside
    # this row. Compare the whole icon, not a lucky centre pixel.
    tile = Image.new('RGBA', (size,size), screen.getpixel((l-1,(t+b)//2))+(255,))
    tile.alpha_composite(art.convert('RGBA').resize(tile.size, Image.Resampling.BILINEAR))
    ref = tile.convert('RGB').resize((24,24))
    def score(i,j):
        seen=screen.crop((i,j,i+size,j+size)).resize(ref.size)
        return sum(ImageStat.Stat(ImageChops.difference(seen,ref)).mean)/3
    error,i,j=min((score(i,j),i,j) for i in range(x-2,x+3) for j in range(y-2,y+3))
    assert error < 8, ('Row image differs from the expected mod artwork',error,x,y)
    return {'box':[i,j,i+size,j+size],'meanChannelError':round(error,2)}


def run():
    _, edition=pair(); player=verified(TMP/'reviewed-player.apk',edition)
    assert edition=='26.15' and ui.shell('getprop','ro.kernel.qemu').strip()==b'1'
    out=TMP/'home-review';out.mkdir();rows=[]
    density=int(re.findall(rb'(?:Physical|Override) density: (\d+)',ui.shell('wm','density'))[-1])
    def row(label, art):
        node=ui.control(label);bounds=list(map(int,re.findall(r'-?\d+',node.get('bounds'))))
        shot=ui.adb('exec-out','screencap','-p');name=f'row-{len(rows)+1}.png';(out/name).write_bytes(shot)
        with Image.open(io.BytesIO(shot)) as im:
            result=crop_score(im.convert('RGB'),art,bounds,density)
        rows.append(dict(label=label,screen=name,sha256=hashlib.sha256(shot).hexdigest(),**result))
    def add(file):
        ui.push(file,file.name);ui.tap(ui.control('Add mod',down=False));ui.tap(ui.control('Choose .roto files'));ui.file_row(file.name)
    icons=ROOT/'1989/mod-studio/app/src/main/res/drawable-nodpi'
    ui.control('Add mod',down=False)
    for label, file in [('Performance Stats, By bufferclick, In use','mod_performance_stats.png'),('Fast Intro mod, By bufferclick, Off','mod_fast_intro.png')]:
        with Image.open(icons/file) as im:row(label,im)
    selector=ROOT/'1989/mods/Granny-Spawn-Selector.roto';add(selector)
    with zipfile.ZipFile(selector) as z:
        icon=Image.open(io.BytesIO(z.read(ICON))).copy();effect=z.read(ROOM)
    name='Granny Spawn Selector, By bufferclick, '
    row(name+'In use',icon)
    # Different author, family, high-contrast colours and exactly the same game
    # slot. A renderer using the stack winner or launcher icon can't pass this.
    alt=Image.new('RGB',(256,256),'#247960');alt.paste('#ffc873',(0,0,128,128));alt.paste('#ffc873',(128,128,256,256))
    png=io.BytesIO();alt.save(png,'PNG');temp=TMP/'Row-Art-Check.roto'
    meta=dict(id='check.row-art',title='Row art check',creator='Second author',version='1.0',target='granny-legacy-android',bundleUuid=compiler.new_bundle())
    compiler.write_archive(temp,meta,[(ICON,png.getvalue()),(ROOM,effect)]);add(temp)
    row('Row art check, By Second author, In use',alt);row(name+'Skipped',icon)
    ui.tap(ui.control(name+'Skipped'));ui.tap(ui.control('Turn off'));row(name+'Off',icon)
    # The default browser need not be online. Inspect only the intent for this
    # single user-facing tap, on this otherwise empty offline emulator.
    action=ui.control('View on GitHub');ui.shell('logcat','-b','events','-c');ui.tap(action)
    events=ui.shell('logcat','-b','events','-d','-s','wm_create_activity','wm_new_intent','am_create_activity','am_new_intent').decode(errors='replace')
    state=ui.shell('dumpsys','activity','activities').decode(errors='replace')
    match=re.search(re.escape(REPO)+r'(?=[,\s}\]]|$)',events+'\n'+state)
    assert match and ('android.intent.action.VIEW' in events or 'android.intent.action.VIEW' in state),'No Android browser intent for the exact player repository'
    result=dict(edition=edition,playerSha256=player['sha256'],rows=rows,openedUri=match.group(),scope='Offline Android 14: imported files, actual row descriptions, screenshot crops and outbound browser intent. No network page-load claim.')
    (out/'home.json').write_text(json.dumps(result,indent=2)+'\n');print('::notice title=Library artwork and project link::'+json.dumps(result))

if __name__=='__main__':
    import traceback
    try:run()
    except Exception:
        print('::error title=Library presentation::'+' | '.join(traceback.format_exc(limit=6).splitlines())[-1800:]);raise
