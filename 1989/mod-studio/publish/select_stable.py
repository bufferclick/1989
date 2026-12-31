"""Prepare a public release receipt from two completed, same-source device runs.
Writes only to a new directory; never publishes, signs or changes a tag.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
from release import BRANCH, REPO, api, check_player_proof, check_room_proof, build_outputs, check_budget_proof, check_caption_review
from upgrade_pair import POPULATED_FROM, edition_code, pair
from run_evidence import outputs

ROOT=Path(__file__).resolve().parents[3]
RESULTS=ROOT/'1989/checks/results/mod-studio'


def prep(build, clock, dest, *, prior=None):
    previous, edition=pair()
    def workflow(run, name):
        route=f'actions/runs/{run}'; record=api(route)
        assert (record['path'],record['conclusion'],record['head_branch'],record['head_repository']['full_name'])==(f'.github/workflows/1989-{name}.yml','success',BRANCH,REPO)
        player = name == 'mod-studio'
        names,writers=build_outputs(edition) if player else ({'compare'},{'intro-restart-timings-not-an-apk':'compare'})
        jobs,artifacts=outputs(api,route,record,names,writers)
        assert all(not a['expired'] and re.fullmatch('sha256:[a-f0-9]{64}',a['digest']) for a in artifacts.values())
        return record['head_sha'],{n:j['id'] for n,j in jobs.items()},artifacts,record['run_attempt']
    source,jobs,arts,attempt=workflow(build,'mod-studio');cs,cj,ca,clock_attempt=workflow(clock,'intro-restart')
    assert cs==source and jobs.keys()==build_outputs(edition)[0] and arts.keys()==build_outputs(edition)[1].keys() and cj.keys()=={'compare'}
    subprocess.run(['git','merge-base','--is-ancestor',source,'HEAD'],check=True)
    notes=lambda job:api(f'check-runs/{job}/annotations?per_page=100')
    def obs(rows, key):
        row,=[json.loads(n['message']) for n in rows if n['title']==key];return row
    idx=obs(notes(jobs['review']),'1989 Android index');oid,h=idx['record.json'];assert re.fullmatch('[0-9a-f]{40}',oid) and re.fullmatch('[0-9a-f]{64}',h)
    b=api('git/blobs/'+oid);assert b['sha']==oid and b['encoding']=='base64' and 0<b['size']<128*1024
    raw=base64.b64decode(''.join(b['content'].split()),validate=True);assert hashlib.sha256(raw).hexdigest()==h and len(raw)==b['size']
    rec=json.loads(raw);check_player_proof(rec);m=rec['manager'];old=json.loads(prior if prior is not None else (RESULTS/f'v{previous}/record.json').read_bytes())['manager']
    assert (rec['source'],rec['run'],m['versionName'],m['versionCode'],m['package'],m['signerSha256'],m['sha256'])==(source,build,edition,edition_code(edition),'app.buffer.n1989.player',old['signerSha256'],idx['1989.apk'][1])
    room_notes=notes(jobs['rooms / separate']);room=obs(room_notes,'Standalone room mod');check_room_proof(room,m,source,build,(ROOT/'1989/mods/Granny-Spawn-Selector.roto').read_bytes())
    budget=None
    if 'rooms / budget' in jobs:
        room['captionMatches']=check_caption_review(room_notes,room)
        budget=obs(notes(jobs['rooms / budget']),'GrannyOptimized benchmark');check_budget_proof(budget,m,source,build)
    times=notes(cj['compare']);clocks={}
    for cond in ('stock','scoped'):
        clocks[cond]={}
        for route in ('fresh','restart'):
            key=f'{cond}-{route}';tim=obs(times,key+' timing');sig=obs(times,key+' signals');assert tim['signals']==sig and tim['gearResponded']
            stamps={k:[t for t,s in sig if s==k] for k in ('loaded','day','control','control tick','load tick')}
            assert all(stamps.values()) and len(stamps['control'])==1 and len(stamps['control tick'])==len(stamps['load tick'])==3
            elapsed=round(stamps['control'][0]-min(stamps['loaded']),3);assert 0<elapsed<120 and elapsed==tim['secondsEntryToControl']
            clocks[cond][route]=dict(secondsLoadedToControl=elapsed,recording=tim['recording'],pid=tim['pid'])
    assert all(clocks['scoped'][r]['secondsLoadedToControl']<clocks['stock'][r]['secondsLoadedToControl'] for r in ('fresh','restart'))
    art=arts['mod-studio-output'];assert art['size_in_bytes']<64<<20
    prov=dict(run=build,attempt=attempt,clockComparison=clock,source=source,artifact=art['id'],archiveDigest=art['digest'],jobs=jobs,sha256={n:idx[n][1] for n in ('record.json','1989.apk')})
    if edition in POPULATED_FROM:
        from retention_evidence import retention
        prov['populatedSave']=retention(api,jobs['build'],arts['populated-save-retention'],source,build,old,m)
    if edition_code(edition)>=26022:
        from older_evidence import evidence
        assert m['minSdk']=='26';prov['olderSigning']=evidence(api,REPO,BRANCH,source,edition)
    receipt=dict(channel='stable',tag='1989-player-v'+edition,run=build,source=source,artifact=art['id'],apkSha256=m['sha256'],clockComparison=clock,tagTarget='reviewed-branch-head')
    features=None
    if edition_code(edition)>=26018:
        from feature_evidence import check_runs
        features=check_runs(api,REPO,BRANCH,source,edition)
    dest.mkdir(parents=True,exist_ok=False);(dest/'record.json').write_bytes(raw)
    for name,data in [('provenance',prov),('clocks',dict(run=clock,attempt=clock_attempt,source=cs,jobs=cj,artifacts={n:a['digest'] for n,a in ca.items()},measurements=clocks)),('release-selector',room),('edition',receipt)]:
        (dest/(name+'.json')).write_text(json.dumps(data,indent=2)+'\n')
    if features:(dest/'new-features.json').write_text(json.dumps(features,indent=2)+'\n')
    if budget:(dest/'benchmark.json').write_text(json.dumps(budget,indent=2)+'\n')
    print('Ready for the gated stable publisher:',receipt['tag'],m['sha256'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('build',type=int);p.add_argument('clock',type=int);p.add_argument('new_directory',type=Path);a=p.parse_args();prep(a.build,a.clock,a.new_directory)
