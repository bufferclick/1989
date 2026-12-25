"""Additional release gates for players that promise retained controls and quiet startup.
These are exact-source side-by-side device fixtures, not substitutes for the stable
APK identity, actual signed-game upgrade, or production OTA checks.
"""
import json,math,re
from statistics import median
from run_evidence import outputs

CHECKS={
    'skin-device':('skin','installed-skin-observations','Installed Granny visuals'),
    'better-controls':('controls','better-controls-gameplay','Better Controls in game'),
    'settings-file':('settings','observed-settings-file','Portable global settings'),
    'boot-check':('startup','observed-startup','Boot comparison'),
}


def require(ok,why):
    if not ok:raise ValueError(why)


def observed(kind,row):
    if kind=='skin-device':
        views=row['views'];overview=row['overview'];apks=row['apks'];cases={'empty','narrow','wide','restored'}
        require(row['isolatedView']=='upperBody' and set(views)==set(overview)==cases and set(apks)=={'original','empty','narrow','wide','restored','disabled'},'Missing installed visual case')
        for v in (views,overview):
            for k in ('narrow','wide','restored'):
                o=v[k];areas=o['foregroundAreas'];change=o['changedShapePixels']
                require(len(areas)==o['frames']>=4 and all(type(a) is int and 100<a<160*144*.76 for a in areas) and type(change) is int and 60<change<=80*80,'Missing moving '+k+' silhouette')
            e=v['empty'];areas=e['foregroundAreas'];require(len(areas)==e['frames']>=6 and e['samplePixels']==160*144 and all(type(x) is int and 0<=x<=e['samplePixels'] for x in areas),'Missing paired whole-inset blank control')
            require(median(v['wide']['foregroundAreas'])>1.3*median(v['narrow']['foregroundAreas']),'Not two distinguishable installed meshes')
        require(max(views['empty']['foregroundAreas'])<=65,'Blank geometry did not isolate the upper body')
        require(overview['empty']['frames']==views['empty']['frames'] and max(overview['empty']['foregroundAreas'])<.65*min(median(overview[k]['foregroundAreas']) for k in ('narrow','wide')),'Unrelated geometry dominates the whole-body measurement')
        require(row['otherOriginalObjectsChecked']>=row['physicsAndAnimationObjects']>10 and len({apks[k] for k in ('narrow','wide','empty')})==3 and all(re.fullmatch(r'[a-f0-9]{64}',h) for h in apks.values()),'Missing installed comparison, original bindings or restoration')
    elif kind=='boot-check':
        def cold(r,visible):return r['sampleHz']==6 and r['stockMatches']>=2 and r['signedFrames']>=2 and (r['signedMatches']>=2 if visible else r['signedMatches']==0)
        require(cold(row['unity'],False) and cold(row['withoutStats'],False) and cold(row['restored'],True) and row['emulatedBatteryC']==[31.6,35.7] and row['creditsUpdate']==['1.0','1.1'],'Missing cold-launch on, off, solo, updated mod or visible battery readings')
    elif kind=='settings-file':
        s=row['sensitivity'];layout=row['layout'];require(s['group'] in ('integers','decimals') and abs(s['differentThumb']-s['importedThumb'])>60 and abs(s['importedThumb']-layout['sensitivityChosen'])<=2 and math.dist(row['differentStick'],row['restoredStick'])>120 and math.dist(row['restoredStick'],layout['movedAt'])<=6 and row['fullDocumentMatchedAfterColdLaunch'] and row['unknownKeyRejected'],'Missing independently changed and restored game controls')
    elif kind=='better-controls':
        require(all(row[k] is True for k in ('oldLocationIgnored','enlargedPauseResponded','stockEditorRestored','portableLayoutRestored')) and math.dist(row['original'],row['moved'])>200 and math.dist(row['moved'],row['coldEditor'])<4 and re.fullmatch(r'Scale: 1[4-9]\d%',row['scale']) and re.fullmatch(r'Opacity: [4-8]\d%',row['opacity']),'Missing effective Unity button and portable editor profile')
    else:raise ValueError('Unknown fixture')


def check_selection(rows, source, edition):
    """Recheck the fixed set of feature receipts when restoring an offline handoff."""
    require(set(rows)==set(CHECKS),'Incomplete feature selection')
    for field in ('run','job','artifact'):
        ids=[r[field] for r in rows.values()]
        require(all(type(i) is int and i>0 for i in ids) and len(set(ids))==len(rows),'Ambiguous feature '+field)
    for kind,r in rows.items():
        row=r['observation']
        require(re.fullmatch('sha256:[a-f0-9]{64}',r['digest']) and (row['edition'],row['source'],row['run'])==(edition,source,r['run']),'Foreign feature observation: '+kind)
        observed(kind,row)


def check_runs(get,repo,branch,source,edition):
    items=get(f'actions/runs?head_sha={source}&event=push&per_page=100')['workflow_runs'];result={}
    for kind,(job,archive,title) in CHECKS.items():
        hits=[r for r in items if (r['path'],r['head_sha'],r['head_branch'],r['head_repository']['full_name'],r['event'])==(f'.github/workflows/1989-{kind}.yml',source,branch,repo,'push')]
        require(len(hits)==1 and hits[0]['conclusion']=='success','Missing exact-source passing '+kind+' workflow');r=hits[0];jobs,arts=outputs(get,'actions/runs/'+str(r['id']),r,{job},{archive:job});j=jobs[job];a=arts[archive]
        require(not a['expired'] and re.fullmatch(r'sha256:[a-f0-9]{64}',a['digest']) and j['head_sha']==source,'Missing observed '+archive)
        rows=[json.loads(x['message']) for x in get(f"check-runs/{j['id']}/annotations?per_page=100") if x['title']==title];require(len(rows)==1,'Missing distinct '+title);row=rows[0]
        result[kind]=dict(run=r['id'],job=j['id'],artifact=a['id'],digest=a['digest'],observation=row)
    check_selection(result,source,edition)
    return result


def announce(kind, record, edition, source, run):
    """Print exactly one gate receipt in a separate, successful workflow step."""
    require((record['edition'],record['source'],record['run'])==(edition,source,run),'Foreign device report')
    observed(kind,record)
    return '::notice title='+CHECKS[kind][2]+'::'+json.dumps(record,separators=(',',':'))


if __name__=='__main__':
    import argparse,os
    from pathlib import Path
    parser=argparse.ArgumentParser();parser.add_argument('kind',choices=CHECKS);parser.add_argument('report',type=Path);args=parser.parse_args()
    require(0<args.report.stat().st_size<64*1024,'Missing or oversized device report')
    print(announce(args.kind,json.loads(args.report.read_bytes()),(Path(__file__).resolve().parents[1]/'version.txt').read_text().strip(),os.environ['GITHUB_SHA'],int(os.environ['GITHUB_RUN_ID'])),flush=True)
