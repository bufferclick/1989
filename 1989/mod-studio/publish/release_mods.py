"""Publish a batch of separate .roto files, never a game, player or working ZIP.
A compatible public player must exist. Rebuild the projects, test Files imports
on that APK, then publish immutable assets plus the cumulative in-app catalogue.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from release import BRANCH, REPO, api, check, check_player_proof, require_public_repository
from upgrade_pair import HERE, CREDITS_NAME, CREDITS_FAMILY, edition_code
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/'1989roto/tools'))
from catalogue import release as release_row

MANIFEST = 'official-mods.json'
NAME = re.compile(r'[A-Za-z0-9-]{1,80}\.roto')
TAG = re.compile(r'roto-mods-([0-9]{2}\.[1-9][0-9]{0,2})')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def version(s):
    check(re.fullmatch(r'[0-9]{1,4}(?:[.][0-9]{1,4}){1,2}', s), 'Invalid mod version')
    parts = list(map(int, s.split('.')))
    return tuple((parts + [0])[:3])


def spec():
    value = json.loads((HERE/'official-batch.json').read_bytes())
    tag, prev, player, packs = (value[k] for k in ('tag','previousCatalogue','player','packs'))
    check(TAG.fullmatch(tag) and edition_code(tag[10:]) >= 26018 and (prev is None or TAG.fullmatch(prev) and edition_code(prev[10:]) < edition_code(tag[10:])), 'Invalid batch tags')
    check(edition_code(player) >= 26018 and 1 <= len(packs) <= 16 and
          all(NAME.fullmatch(n) and edition_code(v) <= edition_code(player) for n,v in packs.items()), 'Invalid batch or minimum player')
    return value


def asset(rel, tag, name):
    url=f'https://github.com/{REPO}/releases/download/{tag}/{name}'
    check(rel['tag_name']==tag and not rel['draft'] and not rel['prerelease'], 'Not a public stable release: '+tag)
    a,=[a for a in rel['assets'] if a['name']==name]
    check(a['browser_download_url']==url and a['state']=='uploaded' and re.fullmatch('sha256:[0-9a-f]{64}',a['digest']), 'Unexpected public asset: '+name)
    return a


def public_file(rel, tag, name, path, limit):
    a=asset(rel,tag,name)
    check(0<a['size']<=limit, 'Public asset size: '+name)
    subprocess.run(['curl','--fail','--silent','--show-error','--location','--proto','=https','--proto-redir','=https',
                    '--retry','2','--max-time','120','--max-filesize',str(a['size']),'-o',path,a['browser_download_url']],check=True)
    raw=path.read_bytes();check(len(raw)==a['size'] and 'sha256:'+sha(raw)==a['digest'], 'Public bytes differ: '+name)
    return raw


def cumulative(prior, rows):
    for group in (prior, rows):
        check(len({r['id'] for r in group}) == len({r['bundleId'] for r in group}) == len(group), 'Duplicate official release families')
    merged={r['id']:r for r in prior}
    for r in rows:
        old=merged.get(r['id'])
        if old is not None:
            check(old['bundleId']==r['bundleId'] and version(old['version'])<version(r['version']), 'Advance the mod version within the original family')
            r = dict(r, legacy=sorted(set(old['legacy']) | set(r['legacy'])))
        merged[r['id']]=r
    check(len(merged)<=256 and len({r['bundleId'] for r in merged.values()})==len(merged), 'Conflicting bundle IDs')
    return list(merged.values())


def batch(folder, cfg, *, rebuild=True):
    rows=[];tag=cfg['tag']
    for name, minimum in cfg['packs'].items():
        path=folder/name
        tracked=(ROOT/'1989/mods'/name).read_bytes()
        if rebuild:
            import projects
            projects.build(projects.load(ROOT/'1989roto'/(path.stem+'.1989project')),path)
            check(path.read_bytes()==tracked, 'Project differs from the tested file: '+name)
        else:
            # The publisher needs only stdlib and the bytes that passed the imports job.
            path.write_bytes(tracked)
        rows.append(release_row(path,tag=tag)|{'requiresPlayer':minimum})
    check(len({r['id'] for r in rows})==len(rows), 'Duplicate mod IDs')
    return rows


def reviewed_origin(record, ticket, edition, source, run):
    # The explicit publisher tags its verified handoff, not the read-only job
    # that observed an older immutable APK. Never rewrite record.source/run.
    q=record['qualification'];p=ticket['replays']['player']
    check(edition==ticket['edition']=='26.23' and ticket['previous']=='26.22' and
          (q['issuedBy'],q['conclusion'],q['automatic'],q['publicationSource'],q['publicationRun'],q['replays'])==
          ('explicit reviewed publication','failure',ticket['qualificationRun'],source,run,ticket['replays']) and
          (record['source'],record['run'],record['manager']['sha256'],record['apkBuild']['source'],record['apkBuild']['run'])==
          (p['source'],p['run'],ticket['apkSha256'],ticket['source'],ticket['run']), 'Wrong reviewed publication or APK')


def prepare(folder, automatic, *, apk, reviewed=False):
    cfg=spec(); tag=cfg['tag']; edition=cfg['player']; player='1989-player-v'+edition; source=os.environ['GITHUB_SHA']
    check((os.environ['GITHUB_REPOSITORY'],os.environ['GITHUB_REF'],os.environ['RUNNER_ENVIRONMENT'])==
          (REPO,'refs/heads/'+BRANCH,'github-hosted'), 'Unexpected pack publisher')
    require_public_repository();folder.mkdir(parents=True,exist_ok=True)
    stable=api('releases/tags/'+player)
    raw=public_file(stable,player,'tested-player.json',folder/'tested-player.json',128<<10);record=json.loads(raw)
    check_player_proof(record);m=record['manager'];a=asset(stable,player,'1989.apk')
    check((m['package'],m['versionName'],m['versionCode'],m['bytes'],'sha256:'+m['sha256'])==
          ('app.buffer.n1989.player',edition,edition_code(edition),a['size'],a['digest']), 'Wrong public player')
    if apk: public_file(stable,player,'1989.apk',folder/'1989.apk',16<<20)
    rows=batch(folder,cfg,rebuild=apk)
    if reviewed:
        reviewed_origin(record,json.loads((HERE/'public-issue.json').read_bytes()),edition,source,int(os.environ['GITHUB_RUN_ID']))
    if automatic or reviewed:
        ota=json.loads((Path(os.environ['RUNNER_TEMP'])/'issued-ota/public-update.json').read_bytes())
        check(api('git/ref/tags/'+player)['object']['sha']==source and (reviewed or source==record['source']) and
              (ota['package'],ota['version'],ota['versionCode'],ota['installed'],ota['automaticDownload'],ota['androidConsent'])==
              (m['package'],edition,m['versionCode'],m['sha256'],True,True) and all(record['sha256'][n]==r['sha256'] for n,r in zip(cfg['packs'],rows,strict=True)),
              'Wrong production OTA, selected player or tested mod bytes')
    else:
        ticket=json.loads((HERE/'pack-only-request.json').read_bytes());check(ticket=={'tag':tag,'player':edition},'Wrong mod-only request')
    # The first batch also has history: a pack already listed on Pages is not
    # a new family. Never issue changed bytes at the same (numeric) mod version.
    site = json.loads((ROOT/'1989roto/web/src/mod-releases.json').read_bytes())
    reviewed={r['id']:r for r in cumulative(site,rows)}
    rows=[reviewed[r['id']] for r in rows]
    if CREDITS_NAME in cfg['packs']:
        r=next(r for r in rows if r['file'].endswith('/'+CREDITS_NAME))
        check(version(r['version']) > version('1.0') and r['id']=='buffer.no-start-credits' and r['bundleId']==CREDITS_FAMILY,'Credits must update 1.0 in place')
    return dict(source=source,tag=tag,player=edition,apk=m['sha256'],rows=rows)


def check_imports(result, selected):
    check(result['selection']==selected and result['mode']=='files' and result['observed']==[
        [r['id'],r['bundleId'],r['version']] for r in selected['rows']], 'Missing Android Files readback on this public APK')
    if 'Better-Controls.roto' in spec()['packs'] and edition_code(selected['player'])>=26023:check(result.get('reviewedBetter') and result['retainedOff'],'Missing Controls confirmation and retained library state')
    check(result['selectedTogether']==len(selected['rows']) and (CREDITS_NAME not in spec()['packs'] or result['retainedOff'] is True), 'Missing multiple selection or retained credits row')


def publish(folder, selected, imports):
    cfg=spec();tag=cfg['tag'];source=selected['source'];rows=selected['rows'];check_imports(imports,selected)
    check(api('git/ref/heads/'+BRANCH)['object']['sha']==source,'Superseded batch')
    tags=[r['ref'][10:] for r in api('git/matching-refs/tags/roto-mods-') if TAG.fullmatch(r['ref'][10:]) and edition_code(r['ref'][20:])>=26018]
    older=[t for t in tags if t!=tag];latest=max(older,key=lambda t:edition_code(t[10:]),default=None)
    check(latest==cfg['previousCatalogue'],'Refusing to omit a newer published catalogue')
    prior=[]
    if latest:
        rel=api('releases/tags/'+latest);old=json.loads(public_file(rel,latest,MANIFEST,folder/'prior.json',256<<10))
        check((old['schema'],old['tag'],old['channel'])==(1,latest,'stable'),'Invalid predecessor catalogue');prior=old['playerUpdates']
    catalogue=dict(schema=1,tag=tag,channel='stable',playerUpdates=cumulative(prior,rows))
    (folder/MANIFEST).write_text(json.dumps(catalogue,indent=2)+'\n')
    names=[*cfg['packs'],MANIFEST]
    if tag not in tags:
        notes=f"Use the public **1989 {cfg['player']}** player for these downloads. **Update** your existing 1989 installation; do not uninstall it or clear data.\n\n"
        for r in rows:notes+=f"- [{r['file'].split('/')[-1]}]({r['file']}) · mod {r['version']}, player {r['requiresPlayer']}+\n"
        notes+='\nUse Add mod → Choose .roto files for first installs. Tap the mod update count for an existing family. Then Sign Granny and confirm Android’s game Update. Pick the individual .roto files, not a source ZIP or the catalogue JSON.\n'
        if 'TEXTURES.roto' in names:notes+='\nYou may import all three together. For this edition, sign with TEXTURES or Better Controls, not both at once. With TEXTURES, also turn off the menu subtitle, scoped intro and room selector.\n'
        subprocess.run(['gh','release','create',tag,*[str(folder/n) for n in names],'--repo',REPO,'--target',source,'--latest=false','--title',tag+' · Android mods','--notes',notes],check=True)
    # A retry may verify an already-issued release, but never replace any bytes.
    rel=api('releases/tags/'+tag)
    check(api('git/ref/tags/'+tag)['object']['sha']==source and sorted(a['name'] for a in rel['assets'])==sorted(names),'Conflicting existing mod release')
    with tempfile.TemporaryDirectory() as t:
        for n in names:
            raw=(folder/n).read_bytes();check(public_file(rel,tag,n,Path(t)/n,len(raw))==raw,'Anonymous readback failed: '+n)
    print('::notice title=Published compatible mod downloads::'+json.dumps(catalogue,separators=(',',':')),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=('prepare','publish','live'));m=p.add_mutually_exclusive_group();m.add_argument('--automatic',action='store_true');m.add_argument('--reviewed',action='store_true');args=p.parse_args()
    folder=Path(os.environ['RUNNER_TEMP'])/'mod-batch';selected=prepare(folder,args.automatic,apk=args.operation!='publish',reviewed=args.reviewed);(folder/'selection.json').write_text(json.dumps(selected)+'\n')
    if args.operation=='publish':publish(folder,selected,json.loads((Path(os.environ['RUNNER_TEMP'])/'imports/imports.json').read_bytes()))
    if args.operation=='live':
        rel=api('releases/tags/'+selected['tag'])
        for n in spec()['packs']:
            want=(folder/n).read_bytes();check(public_file(rel,selected['tag'],n,folder/n,len(want))==want,'Wrong released '+n)
