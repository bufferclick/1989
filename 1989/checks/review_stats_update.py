"""Read only the populated Stats step in a build's verified retention archive.
The build is not a release selection, even if this entire update was playable.
"""
import hashlib
import io
import json
import re
from PIL import Image
from play_menu import labels_match


def review(z, member, root, row):
    def read(name, limit):return member(z,'stats-update/'+name,limit)
    raw=read('joined-upgrade.json',64<<10);g=json.loads(raw)
    issued=json.loads((root/'checks/results/mod-studio/v26.21/record.json').read_bytes())['manager']
    assert (g['run'],g['source'],g['previous'],g['edition'],g['oldPlayer'])==(row['run'],row['source'],'26.21','26.22',issued['sha256'])
    assert g['channel']=='Build-time populated Stats upgrade. Not a release selection or OTA.'
    assert g['statsFrom']==g['statsTo']=='1.2' and g['family']=='16978da8-36a3-4a52-a854-3304743086b3'
    before,after=g['before'],g['after'];assert before['package']==after['package']=='app.buffer.n1989.grannylegacy.modded'
    assert before['launcher']==after['launcher']=='app.buffer.n1989.game.StatsActivity' and len(before['signerSha256'])==1 and before['signerSha256']==after['signerSha256']
    assert g['oldPlayer']!=g['newPlayer'] and before['sha256']==g['gameAfterPlayerUpdate']!=after['sha256'] and before['hostSha256']!=after['hostSha256']
    assert all(re.fullmatch('[a-f0-9]{64}',v) for v in (g['newPlayer'],before['sha256'],after['sha256'],before['hostSha256'],after['hostSha256'],*before['signerSha256']))
    assert (before['initialFadeAlpha'],after['initialFadeAlpha'])==(1,0)
    repair=g['repair'];h=after['installerHandoff'];assert h['pid']>0 and h['coldPid']>0 and h['pid']!=h['coldPid']==repair['coldGameplay']['pid']
    assert repair['oldSavedRenderer']==h['selected']==repair['newSelectedRenderer']==repair['resetFrom']=='OpenGL ES 3' and re.match(r'OpenGL ES 3\.\d+\b',h['active'])
    assert repair['beforeBalance']==repair['afterBalance']==937 and repair['beforeOwned'] and repair['afterOwned'] and repair['resetTo']=='Auto' and repair['resetKeptExport']
    for key in ('output','coldOutput'):
        t=h[key];assert 0<t['first']<t['asked']<t['afterReply']
    refs=root/'checks/results/mobile-1.3.3';frames={}
    for name,reference,boxes in (
        ('installer-handoff-title','play-menu/before-play.png',((878,51,1248,225),(1103,238,1248,296),(258,348,426,432),(268,552,389,604))),
        ('installer-handoff-options','play-menu/after-play-8s.png',((815,222,941,253),(626,25,827,67))),
        ('first-cold-hud','catalog-pages/after-tips-50.png',((32,32,94,92),(136,96,194,228))),
        ('first-cold-pause','file-desk/gear-6-ui.png',((644,51,804,100),(884,470,1011,514)))):
        png=read(name+'.png',4<<20)
        with Image.open(io.BytesIO(png)) as im:assert im.format=='PNG' and im.size==(1440,720)
        with Image.open(refs/reference) as ref:scores=labels_match(png,ref.convert('L'),boxes)
        assert scores, 'Original game regions no longer match: '+name
        frames[name]=dict(sha256=hashlib.sha256(png).hexdigest(),overlaps=scores)
    assert frames['first-cold-hud']['sha256']==repair['coldGameplay']['hudSha256'] and frames['first-cold-pause']['sha256']==repair['coldGameplay']['pauseSha256']
    return dict(source=g['source'],run=g['run'],receipt=hashlib.sha256(raw).hexdigest(),previousPlayer=g['oldPlayer'],candidatePlayer=g['newPlayer'],
                gameAfterPlayerUpdate=g['gameAfterPlayerUpdate'],before=before,after=after,repair=repair,frames=frames)
