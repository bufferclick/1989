"""Read back the four actual measurement notices of a successful, pinned Android run."""
import argparse,json,re,subprocess
from pathlib import Path

REPO='bufferclick/1989';BRANCH='arena/8537d727-captest'
def get(route):return json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/{route}']))

def collect(run_id,revision):
    source=subprocess.check_output(['git','rev-parse',revision+'^{commit}'],text=True).strip();route=f'actions/runs/{int(run_id)}';r=get(route)
    assert (r['head_repository']['full_name'],r['head_branch'],r['head_sha'],r['path'],r['conclusion'])==(REPO,BRANCH,source,'.github/workflows/1989-intro-restart.yml','success');j,=get(route+'/jobs')['jobs'];assert (j['name'],j['conclusion'])==('compare','success')
    artifact,=get(route+'/artifacts')['artifacts'];assert artifact['name']=='intro-restart-timings-not-an-apk' and not artifact['expired']
    notes=get(f"check-runs/{j['id']}/annotations?per_page=100");rows={}
    for n in notes:
        m=re.fullmatch(r'(stock|scoped)-(fresh|restart) timing',n.get('title') or '')
        if not m:continue
        group,route=m.groups();d=json.loads(n['message']);assert d['gearResponded'] and d['recording']==f'{group}-{route}.mp4';stamps={k:[t for t,s in d['signals'] if s==k] for k in ('loaded','day','control','load tick','control tick')}
        assert len(stamps['control'])==1 and all(stamps.values());start=min(stamps['loaded']);day=min(stamps['day']);control=stamps['control'][0];assert start<=day<control
        probes={}
        for key,field in [('load tick','intro8ScaledSecondsWall'),('control tick','play4ScaledSecondsWall')]:
            a,b,c=stamps[key];assert a<=b<=c;probes[field]=round(c-a,3)
        row=dict(pid=d['pid'],input=d['initiatedBy'],secondsLoadedToControl=round(control-start,3),secondsDayToControl=round(control-day,3),**probes,recording=d['recording'],matchedHUD=d['matchedHUDSeconds'],pauseResponded=d['gearResponded'])
        assert route not in rows.setdefault(group,{});rows[group][route]=row
    assert set(rows)=={'stock','scoped'} and all(set(g)=={'fresh','restart'} and g['fresh']['pid']==g['restart']['pid'] for g in rows.values())
    for route in ('fresh','restart'):
        a,b=rows['stock'][route],rows['scoped'][route];assert b['secondsLoadedToControl']<.8*a['secondsLoadedToControl'] and b['secondsDayToControl']<.8*a['secondsDayToControl']
    return dict(run=run_id,source=source,job=j['id'],artifact=artifact['id'],artifactDigest=artifact['digest'],api=34,scope='Same pinned mobile game and witnesses. Stock comparison sets no clock. Wall seconds are not an FPS or loading-I/O guarantee. Tap positions are emulator pixels, not player instructions.',measurements=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=int);p.add_argument('revision');p.add_argument('output',type=Path);a=p.parse_args();r=collect(a.run,a.revision);a.output.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r['measurements'],indent=2))
