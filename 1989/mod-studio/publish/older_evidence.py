"""Oreo Files signing is not an ARM install. Require both it and the constrained
real install/update before advertising the new floor; never supply a shipping APK.
"""
import json
import re
from run_evidence import outputs

MATRIX={26:'device (26, x86, 1536)',30:'device (30, x86_64, 2048)'}
GAME='app.buffer.n1989.grannylegacy.modded'


def require(ok):
    if not ok:raise ValueError('Missing older Android signing or same-key update evidence')


def check(row,api,source,run,edition):
    require((row['api'],row['source'],row['run'],row['edition'])==(api,source,run,edition) and row['sourcePicker'] is (api==26) and row['modSource']==('Files' if api==26 else 'catalogue'))
    require(row['mods']==['Performance Stats','Fast Intro'] and row['twoModVerifiedInstaller'] is True and
            1_100_000_000<row['freeBeforeSign']<1_300_000_000 and re.fullmatch('[0-9a-f]{64}',row['player']))
    require(0<row['ramKiB']<={26:1664,30:2176}[api]*1024 and 0<row['verifiedHeapBytes']<=row['ramKiB']*1024 and row['abis'])
    require(0<=row['heldJavaBytes']<row['verifiedHeapBytes'] and 0<row['verifiedHeapBytes']-row['heldJavaBytes']==row['unreservedHeapBytes']<=96*1024**2)
    arm=bool(set(row['abis']) & {'arm64-v8a','armeabi-v7a'})
    if not arm:
        require(api==26 and row.get('installSkipped')=='No ARM game ABI on this AVD' and not {'install','update'} & row.keys());return
    first,last=row['install'],row['update'];require('installSkipped' not in row)
    require(first['package']==last['package']==GAME and first['signer']==last['signer'] and re.fullmatch('[0-9a-f]{64}',first['signer']) and
            first['firstInstallTime'] and first['firstInstallTime']==last['firstInstallTime'] and first['apk']!=last['apk'] and
            all(re.fullmatch('[0-9a-f]{64}',r['apk']) for r in (first,last)) and
            first['config']==['meter=true','introMode=true','saturation=1.0'] and last['config']==['meter=true','introMode=true','saturation=2.0'])


def evidence(get,repo,branch,source,edition):
    items=get(f'actions/runs?head_sha={source}&event=push&per_page=100')['workflow_runs']
    hits=[r for r in items if (r['event'],r['head_sha'],r['head_branch'],r['head_repository']['full_name'],r['path'])==('push',source,branch,repo,'.github/workflows/1989-older-signing.yml')]
    require(len(hits)==1 and hits[0]['conclusion']=='success');run=hits[0];route='actions/runs/'+str(run['id'])
    names={f'older-signing-api-{api}':job for api,job in MATRIX.items()};jobs,arts=outputs(get,route,run,set(MATRIX.values()),names);devices={}
    for api,name in MATRIX.items():
        j=jobs[name];a=arts[f'older-signing-api-{api}'];require(j['head_sha']==source and not a['expired'] and re.fullmatch(r'sha256:[a-f0-9]{64}',a['digest']))
        notes=[n for n in get(f"check-runs/{j['id']}/annotations?per_page=100") if n['title']=='Older Android signing' and n['annotation_level']=='notice'];require(len(notes)==1)
        row=json.loads(notes[0]['message']);check(row,api,source,run['id'],edition)
        devices[str(api)]=dict(job=j['id'],artifact=a['id'],digest=a['digest'],observation=row)
    return dict(run=run['id'],source=source,devices=devices)
