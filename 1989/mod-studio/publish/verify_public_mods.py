"""Repeat the phone readback of an issued batch. Read-only: never rebuild or publish.
Start with the successful Files job's exact selection, then get the APK, catalogue
and individual mods from their anonymous public download URLs on a fresh runner.
"""
import json
import os
from pathlib import Path
import re

from release_mods import BRANCH, HERE, MANIFEST, REPO, api, asset, check, check_imports, public_file, sha, spec
from upgrade_pair import edition_code


def selection(cfg, ticket):
    tag = cfg['tag']
    check(set(ticket) == {'tag','importsJob'} and ticket['tag'] == tag and
          type(ticket['importsJob']) is int and ticket['importsJob'] > 0, 'Expected an issued batch and its passing imports job')
    ref = api('git/ref/tags/'+tag)['object']; job = api(f"actions/jobs/{ticket['importsJob']}")
    run = api(f"actions/runs/{job['run_id']}")
    allowed = {'.github/workflows/1989-auto-player-release.yml':'mods / imports',
               '.github/workflows/1989-public-issue.yml':'mods / imports',
               '.github/workflows/1989-publish-mods.yml':'imports'}
    check(ref['type']=='commit' and ref['sha']==job['head_sha']==run['head_sha'] and job['conclusion']=='success' and
          run['status']=='completed' and allowed.get(run['path'])==job['name'] and job['id']==ticket['importsJob'] and
          (run['event'],run['head_branch'],run['head_repository']['full_name'])==('push',BRANCH,REPO), 'Not the issued batch’s passing Files check')
    proof, = [json.loads(n['message']) for n in api(f"check-runs/{job['id']}/annotations?per_page=100")
              if n['title']=='Verified mod imports files' and n['annotation_level']=='notice']
    sel = proof['selection']
    check((sel['tag'],sel['source'],sel['player'])==(tag,ref['sha'],cfg['player']) and
          len(sel['rows'])==len(cfg['packs']) and re.fullmatch(r'[a-f0-9]{64}',sel['apk']), 'Wrong issued selection')
    check_imports(proof,sel)
    return sel


def check_catalogue(cfg, sel, feed):
    check((feed['schema'],feed['tag'],feed['channel'])==(1,cfg['tag'],'stable'), 'Wrong public catalogue')
    published = feed['playerUpdates']; ids = {r['id']:r for r in published}
    check(len(published)==len(ids)==len({r['bundleId'] for r in published})<=256, 'Ambiguous published families')
    for (name,minimum),r in zip(cfg['packs'].items(),sel['rows'],strict=True):
        actual = ids[r['id']]
        check(actual['file']==r['file']==f"https://github.com/{REPO}/releases/download/{cfg['tag']}/{name}" and
              r['requiresPlayer']==minimum and type(r['bytes']) is int and 0<r['bytes']<=17<<20 and
              {k:v for k,v in actual.items() if k!='legacy'}=={k:v for k,v in r.items() if k!='legacy'} and
              set(r['legacy'])<=set(actual['legacy']), 'Published row differs from the Files selection: '+name)


def stage(folder):
    cfg=spec(); ticket=json.loads((HERE/'verify-published-mods.json').read_bytes());sel=selection(cfg,ticket)
    folder.mkdir(parents=True,exist_ok=False)
    player='1989-player-v'+cfg['player'];rel=api('releases/tags/'+player);tag=cfg['tag'];mods=api('releases/tags/'+tag)
    check({a['name'] for a in mods['assets']}==set(cfg['packs'])|{MANIFEST}, 'Unexpected published batch assets')
    apk=asset(rel,player,'1989.apk');report=json.loads(public_file(rel,player,'tested-player.json',folder/'tested-player.json',128<<10))
    m=report['manager'];check((m['package'],m['versionName'],m['versionCode'],m['bytes'],m['sha256'],'sha256:'+sel['apk'])==
        ('app.buffer.n1989.player',cfg['player'],edition_code(cfg['player']),apk['size'],sel['apk'],apk['digest']), 'Not the public APK used for the imports')
    public_file(rel,player,'1989.apk',folder/'1989.apk',16<<20)
    feed=json.loads(public_file(mods,tag,MANIFEST,folder/MANIFEST,256<<10));check_catalogue(cfg,sel,feed)
    for name,r in zip(cfg['packs'],sel['rows'],strict=True):
        raw=public_file(mods,tag,name,folder/name,r['bytes']);check((len(raw),sha(raw))==(r['bytes'],r['sha256']), 'Changed mod: '+name)
    (folder/'selection.json').write_text(json.dumps(sel)+'\n')
    print('Read back the issued APK, catalogue and '+str(len(sel['rows']))+' original pack downloads. No release changes.')


if __name__=='__main__':stage(Path(os.environ['RUNNER_TEMP'])/'mod-batch')
