"""Use two existing game copies and both players on the ordinary disposable AVD.
Inspecting a row is read-only. Only a confirmed selection may change the target.
"""
import re


def check(r, isolated):
    ui=r.ui
    player=r.M;other=player+'.rehearsal';primary=r.COPY
    assert player=='app.buffer.n1989.player' and r.shell('getprop','ro.kernel.qemu')=='1'

    def snapshot():
        packages=r.shell('pm','list','packages','app.buffer.n1989.').splitlines()
        result={}
        for p in (primary,isolated):
            path=r.shell('pm','path',p).removeprefix('package:');assert path.startswith('/data/app/') and '\n' not in path
            digest=r.shell('sha256sum',path).split()[0];assert re.fullmatch('[a-f0-9]{64}',digest);result[p]=digest
        return sorted(packages),result

    def node(pkg,text):
        return ui.wait(lambda n:n.get('package')==pkg and ui.label(n).casefold()==text.casefold() and n.get('enabled')=='true')
    def click(pkg,text):ui.tap(node(pkg,text))
    def menu(pkg,text):click(pkg,'More options');click(pkg,text)
    def inspect(pkg,game,status,*,from_list=False):
        if not from_list:menu(pkg,'Installed game copies')
        node(pkg,'Installed game copies')
        ui.tap(ui.wait(lambda n:n.get('package')==pkg and ui.label(n).partition('\n')[2]==game+status))
        node(pkg,'Game copy details')
        return ui.label(ui.wait(lambda n:n.get('package')==pkg and ui.label(n).startswith('Game copy ID: '+game+'\nFirst installed: ') and '\nLast app update: ' in ui.label(n)))
    def target(game):
        menu(player,'Game file');ui.wait(lambda n:n.get('package')==player and 'Game copy ID: '+game+'.' in ui.label(n));click(player,'Close')

    before=snapshot()
    assert 'Selected for Global settings.' in inspect(player,primary,'  ·  selected');click(player,'Close')
    assert 'Signed by this player.' in inspect(player,isolated,'');click(player,'Close');target(primary)
    # A deliberate switch, not a fall-through to an empty game. The isolated
    # game's old manifest does not gain document transfer just by being selected.
    inspect(player,isolated,'');click(player,'Select copy');target(isolated)
    menu(player,'Global settings file');ui.wait(lambda n:n.get('package')==player and ui.label(n).startswith('This installed copy does not offer document transfer.'));click(player,'OK')
    inspect(player,primary,'');click(player,'Select copy');target(primary)
    # The independently installed rehearsal player has mods, but owns NEITHER
    # game. It must not guess, update one, or manufacture a new Global game.
    r.base.start(other,'app.buffer.n1989.studio.ModStudio');node(other,r.EDITION)
    sign=ui.wait(lambda n:n.get('package')==other and re.fullmatch(r'Sign Granny with [1-9]\d* mods?',ui.label(n)) and n.get('enabled')=='true')
    ui.tap(sign);node(other,'Check your game copy first');click(other,'Installed game copies')
    assert 'Different signer.' in inspect(other,primary,'  ·  different signer',from_list=True)
    assert not any(n.get('package')==other and ui.label(n).casefold()=='select copy' for n in ui.tree());click(other,'Close')
    menu(other,'Global settings file');ui.wait(lambda n:n.get('package')==other and ui.label(n).startswith('No global game is selected.'));click(other,'OK')
    r.home();target(primary);assert snapshot()==before
    print('::notice title=Save-target selection::Inspect/Close kept the target. Both explicit same-key switches succeeded, the other player was refused, and both installed game APKs remained unchanged.',flush=True)
    return dict(inspectKeptTarget=True,explicitSwitches=[isolated,primary],differentSignerBlocked=True,unchangedGameApks=before[1])
