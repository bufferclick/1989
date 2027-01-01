"""Replay the two corrected Android trials against ONE already signed 26.23 APK.
The original build completed both populated upgrades before its separate UI
selector stopped. Never substitute the output of a fixture build or a new key.
"""
import argparse
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from automatic import issued_record
from feature_evidence import checks_for, observed
from public_issue import BUILDER, QUALIFIER, PACKAGE, check_source, publish_verified, verify_android
from release import BRANCH, HERE, NAME, REPO, api, check, check_player_proof, check_standalone_player, require_public_repository, sha
from retention_evidence import retention
from upgrade_pair import pair

PREVIOUS, VERSION = '26.22', '26.23'
GAME_STEPS = ('Update the public populated Stats game and play from the installer',
              'Retain a populated public save across both in-place updates')
REPLAY_STEP = 'Build, sign and export from the actual manager; install and compare both games'
PACKS = ('Dynamic-Joystick.roto', 'No-Annoying-Controls.roto', 'Better-Controls.roto')


def member(archive, name, limit):
    hits = [e for e in archive.infolist() if e.filename == name]
    check(len(hits) == 1 and 0 < hits[0].file_size <= limit, 'Missing or ambiguous archive member: '+name)
    return archive.read(hits[0])


def notice(job, title):
    row, = [json.loads(a['message']) for a in api(f'check-runs/{job}/annotations?per_page=100')
            if a['annotation_level'] == 'notice' and a['title'] == title]
    return row


def upgraded(stats, ticket, previous):
    before, after = stats['before'], stats['after']; repair = stats['repair']; entry = after['installerHandoff']
    check((stats['previous'],stats['edition'],stats['source'],stats['run'],stats['oldPlayer'],stats['newPlayer']) ==
          (PREVIOUS,VERSION,ticket['source'],ticket['run'],previous['sha256'],ticket['apkSha256']) and
          before['package'] == after['package'] == 'app.buffer.n1989.grannylegacy.modded' and
          before['sha256'] == stats['gameAfterPlayerUpdate'] != after['sha256'] and before['signerSha256'] == after['signerSha256'] and
          entry['pid'] != entry['coldPid'] == repair['coldGameplay']['pid'] and entry['selected'] == 'OpenGL ES 3' and
          repair['coldPlayable'] and repair['beforeOwned'] and repair['afterOwned'] and
          repair['beforeBalance'] == repair['afterBalance'] == 937, 'Not the observed two-step populated Stats upgrade')
    for output in (entry['output'],entry['coldOutput']):
        check(0 < output['first'] < output['asked'] < output['afterReply'], 'Missing installer or cold first Play')


def selected(folder):
    t=json.loads((HERE/'public-issue.json').read_bytes()); src=t['source']; run=t['run']; target=os.environ['GITHUB_SHA']
    check((os.environ.get('GITHUB_REPOSITORY'),os.environ.get('GITHUB_REF'),os.environ.get('RUNNER_ENVIRONMENT')) ==
          (REPO,'refs/heads/'+BRANCH,'github-hosted'), 'Unexpected reviewed release context')
    check(pair()==(t['previous'],t['edition'])==(PREVIOUS,VERSION) and
          all(re.fullmatch(r'[0-9a-f]{40}',v) for v in (src,target)) and
          all(re.fullmatch(r'[0-9a-f]{64}',t[k]) for k in ('archiveSha256','apkSha256')), 'Wrong explicit release request')
    require_public_repository();subprocess.run(['git','merge-base','--is-ancestor',src,target],check=True)
    build=api(f'actions/runs/{run}');check_source(build,BUILDER,src)
    qual=api(f"actions/runs/{t['qualificationRun']}");check_source(qual,QUALIFIER,src)
    job=api(f"actions/jobs/{t['buildJob']}")
    check((job['name'],job['run_id'],job['run_attempt'],job['head_sha'],build['conclusion'],qual['conclusion']) ==
          ('build',run,build['run_attempt'],src,'failure','failure'), 'Different stopped release or build')
    steps={s['name']:s['conclusion'] for s in job['steps']}
    check([k for k,v in steps.items() if v=='failure']==[REPLAY_STEP] and
          all(steps.get(k)=='success' for k in (*GAME_STEPS,'Sign the permanent player with its retained release identity (no fallback)')),
          'Missing production signing, save retention or first Play')
    # Automatically issued predecessors may have no checked-in record. Resolve
    # the original, bounded release asset, never a reconstructed manager record.
    prior_raw=issued_record(PREVIOUS);check(sha(prior_raw)==t['previousRecordSha256'],'Different issued predecessor record')
    prior=json.loads(prior_raw)['manager'];signer,=prior['signerSha256']
    rel=api('releases/tags/1989-player-v'+PREVIOUS);files={f['name']:f['digest'] for f in rel['assets']}
    check(not rel['draft'] and not rel['prerelease'] and files.get('tested-player.json')=='sha256:'+sha(prior_raw) and
          files.get(NAME)=='sha256:'+prior['sha256'], 'Not the currently issued predecessor APK and record')
    a=api(f"actions/artifacts/{t['artifact']}")
    check((a['name'],a['workflow_run']['id'],a['workflow_run']['head_sha'],a['digest'])==('mod-studio-output',run,src,'sha256:'+t['archiveSha256']) and
          not a['expired'] and 0<a['size_in_bytes']<64<<20 and job['started_at']<=a['created_at']<=job['completed_at'], 'Not the requested build output')
    raw=subprocess.check_output(['gh','api',f"repos/{REPO}/actions/artifacts/{a['id']}/zip"])
    check(len(raw)==a['size_in_bytes'] and sha(raw)==t['archiveSha256'],'Archive digest mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        apk=member(archive,NAME,16<<20)
        for n in PACKS:
            pack=member(archive,n,256<<10);check(pack==(HERE.parents[1]/'mods'/n).read_bytes(),'Different tested mod: '+n)
            (folder/n).write_bytes(pack)
    check(sha(apk)==t['apkSha256'],'Different production APK');check_standalone_player(apk,requires_visual=True,edition=VERSION)
    app=folder/NAME;app.write_bytes(apk);verify_android(app,Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0',VERSION,signer)
    m=dict(package=PACKAGE,versionName=VERSION,versionCode=26023,bytes=len(apk),sha256=sha(apk),signerSha256=[signer])
    save,=[v for v in api(f'actions/runs/{run}/artifacts')['artifacts'] if v['name']=='populated-save-retention']
    retention(api,job['id'],save,src,run,prior,m)
    stats=notice(job['id'],'Observed player to game update');upgraded(stats,t,prior)
    with zipfile.ZipFile(app) as z:check(sha(z.read('assets/frame-meter.bin'))==stats['after']['hostSha256'],'Not the tested game host')
    return t,m,app


def replay_record(record,touch,t,manager,source,run):
    check((record['source'],record['run'],record['api'])==(source,run,34) and
          all(record['manager'].get(k)==v for k,v in manager.items()) and record['sha256'][NAME]==manager['sha256'] and
          all(record['sha256'][n]==sha((HERE.parents[1]/'mods'/n).read_bytes()) for n in PACKS), 'Not a device replay of this exact APK')
    check_player_proof(record)
    check((touch['edition'],touch['source'],touch['run'],touch['playerSha256']) == (VERSION,source,run,manager['sha256']), 'Not the companion touch replay')
    observed('touch-mods',touch)
    return dict(record,apkBuild=dict(source=t['source'],run=t['run'],job=t['buildJob'],artifact=t['artifact'],archiveSha256=t['archiveSha256']),
                qualification=dict(automatic=t['qualificationRun'],conclusion='failure',issuedBy='explicit reviewed publication'),touchTrials=touch)


def issue(folder):
    t,m,app=selected(folder);target=os.environ['GITHUB_SHA'];run=int(os.environ['GITHUB_RUN_ID']);tmp=Path(os.environ['RUNNER_TEMP'])
    def small(path):
        check(0<path.stat().st_size<128<<10,'Unexpected replay record size');return json.loads(path.read_bytes())
    record=replay_record(small(tmp/'player-replay/record.json'),small(tmp/'touch-replay/touch-mods.json'),t,m,target,run)
    # The menu failure isn't hidden by either replay. The specified editor,
    # models/restore and native-catalogue observations ARE from the APK source.
    runs=api(f"actions/runs?head_sha={t['source']}&event=push&per_page=100")['workflow_runs']
    features={}
    for kind in ('better-controls','skin-device','native-catalogue'):
        path=f'.github/workflows/1989-{kind}.yml';r,=[r for r in runs if r['path']==path];check_source(r,path,t['source'])
        name,_,title=checks_for(VERSION)[kind];j,=[j for j in api(f"actions/runs/{r['id']}/jobs")['jobs'] if j['name']==name]
        check(r['conclusion']==j['conclusion']=='success' and j['head_sha']==t['source'],'Did not pass: '+kind)
        row=notice(j['id'],title);check((row['edition'],row['run'],row['source'])==(VERSION,r['id'],t['source']),'Wrong feature observation');observed(kind,row)
        features[kind]=dict(run=r['id'],job=j['id'])
    record['featureJobs']=features
    publish_verified(folder,app,(json.dumps(record,indent=2)+'\n').encode(),m['signerSha256'][0],VERSION,PREVIOUS,t['source'],target)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','publish'));args=p.parse_args()
    if args.action=='prepare':
        studio=Path(os.environ['RUNNER_TEMP'])/'studio';out=studio/'out';out.mkdir(parents=True,exist_ok=True)
        selected(out);(studio/'manager-package').write_text(PACKAGE+'\n')
    else:
        with tempfile.TemporaryDirectory() as d:issue(Path(d))
