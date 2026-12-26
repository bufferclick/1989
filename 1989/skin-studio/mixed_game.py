"""One real sign with the formerly conflicting packs. No camera, memory inspection or synthetic game input source."""
import json, os, re, sys, traceback, zipfile
from pathlib import Path
from PIL import Image, ImageChops
HERE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(HERE/'spawn-build'))
from check_game import actor, caption, encode, inspect, probe, rig, r, title
from import_test import choose, play
from recipe import ASSET, read, select


def run():
    assert r.M=='app.buffer.n1989.player.rehearsal'
    spec,_=inspect(r.APK);bones,world=rig(spec);geometry=probe(bones,world,'narrow')
    model=r.D/'mixed-visual.glb';model.write_bytes(encode(bones,geometry))
    r.install_stock(r.APK);assert 'Success' in r.adb('install',r.MANAGER);r.home();r.ui.push(model,model.name)
    packs=['Legacy-Granny','Fast-Intro','Granny-Spawn-Selector','Better-Controls','No-Start-Credits','TEXTURES']
    for name in packs:
        path=HERE/'mods'/(name+'.roto');r.ui.push(path,path.name);r.add(path.name)
    r.own(r.count(len(packs)));r.click('TEXTURES, By bufferclick, In use');r.click('Choose Granny visual');r.click('Choose GLB in Files');r.ui.file_row(model.name);r.own('Selected ',how='prefix');r.click('Return to 1989')
    r.ui.tap(r.tap_sign(len(packs),'Install'));r.opened_game(r.COPY);title(r.COPY)
    # With a subtitle there is lettering at y=317. Measure the *entire* 307×84
    # frame at y=347–430 separately; don't count the subtitle as part of it.
    region=(940,338,1332,458);caption(r.COPY,'mixed',True,region)
    im=Image.open(r.OUT/'skin-mixed-title.png').crop(region).convert('L').point(lambda p:255 if p>=178 else 0,'1');mask=im.crop(im.getbbox())
    with Image.open(HERE/'checks/results/working-player/controls-and-startup/skin-title-control.png') as ref:
        assert abs(mask.width-ref.width)<=3 and abs(mask.height-ref.height)<=3;mask=mask.resize(ref.size)
        overlap=ImageChops.logical_and(mask,ref).histogram()[-1]/ImageChops.logical_or(mask,ref).histogram()[-1];assert overlap>.82,overlap
    intro=r.intro_tools();intro.tap(r.COPY,1100,390);r.own('Custom Granny visual selected');r.shell('input','keyevent','KEYCODE_BACK');r.opened_game(r.COPY);title(r.COPY)
    file=r.installed_copy(r.COPY)
    with zipfile.ZipFile(file) as z:
        banks,_=select(z.read(ASSET),re.compile(r'level1|sharedassets0\.assets'));scene=read(banks['level1']);mesh=actor(scene).read_typetree()['m_Mesh'];common=read(banks['sharedassets0.assets']);assert mesh['m_FileID']==3 and mesh['m_PathID']!=588
        obj=common.objects[mesh['m_PathID']];assert obj.peek_name()=='1989 chosen visual' and any(obj.read_typetree()['m_VertexData']['m_DataSize']);assert b'quietStart=true' in z.read('assets/1989-game.properties')
    x=choose(intro,2,'mixed-room');played=play(intro,'mixed')
    on=r.identity(file);r.home()
    for title_,author in [('TEXTURES','bufferclick'),('No Start Credits','bufferclick'),('Better Controls','bufferclick'),('Granny Spawn Selector','bufferclick'),('Fast Intro mod','bufferclick'),('Legacy: Granny','Buffer')]:
        r.click(f'{title_}, By {author}, In use');r.click('Turn off')
    r.ui.tap(r.tap_sign(0,'Update'));r.opened_game(r.COPY);title(r.COPY);caption(r.COPY,'mixed-off',False);off=r.installed_copy(r.COPY)
    with zipfile.ZipFile(off) as z,zipfile.ZipFile(r.APK) as stock:assert z.read(ASSET)==stock.read(ASSET)
    assert r.identity(off)['signerSha256']==on['signerSha256'];result=dict(source=os.environ['GITHUB_SHA'],edition=r.EDITION,run=int(os.environ['GITHUB_RUN_ID']),enabled=packs,game=on['sha256'],selectedMesh=mesh['m_PathID'],roomStop=3,x=x,titleMaskIoU=overlap,restoredBundle=True,sameSigner=True,**played)
    (r.OUT/'mixed.json').write_text(json.dumps(result,indent=2)+'\n');print('::notice title=Mixed visual and controls game::'+json.dumps(result),flush=True)


if __name__=='__main__':
    try:run()
    except Exception:print('::error title=Mixed profile check::'+' | '.join(traceback.format_exc(limit=7).splitlines())[-2000:],flush=True);raise
