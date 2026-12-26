"""One real sign with the formerly conflicting packs. No camera, memory inspection or synthetic game input source."""
import json, os, re, sys, traceback, zipfile
from pathlib import Path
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
    r.ui.tap(r.tap_sign(len(packs),'Install'));r.opened_game(r.COPY);title(r.COPY);caption(r.COPY,'mixed',True)
    file=r.installed_copy(r.COPY)
    with zipfile.ZipFile(file) as z:
        banks,_=select(z.read(ASSET),re.compile(r'level1|sharedassets0\.assets'));scene=read(banks['level1']);mesh=actor(scene).read_typetree()['m_Mesh'];common=read(banks['sharedassets0.assets']);assert mesh['m_FileID']==3 and mesh['m_PathID']!=588
        obj=common.objects[mesh['m_PathID']];assert obj.peek_name()=='1989 chosen visual' and any(obj.read_typetree()['m_VertexData']['m_DataSize']);assert b'quietStart=true' in z.read('assets/1989-game.properties')
    intro=r.intro_tools();x=choose(intro,2,'mixed-room');played=play(intro,'mixed')
    r.home();r.own(r.count(len(packs)));result=dict(source=os.environ['GITHUB_SHA'],enabled=packs,game=r.identity(file)['sha256'],selectedMesh=mesh['m_PathID'],roomStop=3,x=x,**played)
    (r.OUT/'mixed.json').write_text(json.dumps(result,indent=2)+'\n');print('::notice title=Mixed visual and controls game::'+json.dumps(result),flush=True)


if __name__=='__main__':
    try:run()
    except Exception:print('::error title=Mixed profile check::'+' | '.join(traceback.format_exc(limit=7).splitlines())[-2000:],flush=True);raise
