"""Re-read the exact two videos stored with the release candidate, without a publishing token."""
import argparse,hashlib,json,os,re,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'intro-lab'),str(ROOT/'mod-studio/tools'),str(ROOT/'mod-studio/publish')]
from landmarks import analyze_intro
from release import check_player_proof
from upgrade_pair import pair, edition_code

def main():
    repo='bufferclick/1989';assert os.environ['GITHUB_REPOSITORY']==repo and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',action='store_true',help='Review the current player candidate without a release receipt.')
    previous,version=pair()
    candidate=ROOT/f'checks/results/mod-studio/v{version}'
    observed=json.loads((candidate/'provenance.json').read_text());raw=(candidate/'record.json').read_bytes();device=json.loads(raw)
    assert hashlib.sha256(raw).hexdigest()==observed['sha256']['record.json']
    assert (device['run'],device['source'])==(observed['run'],observed['source'])
    m=device['manager'];assert (m['versionName'],m['versionCode'])==(version,edition_code(version)) and m['package']=='app.buffer.n1989.player', 'Stable update requires the permanent player, never a preview'
    evidence={k:observed[k] for k in ('run','source','artifact','clockComparison')}
    evidence.update(apkSha256=m['sha256'],channel='stable')
    if not parser.parse_args().candidate:
        receipt=json.loads((ROOT/'mod-studio/publish/edition.json').read_text())
        assert all(receipt[k]==v for k,v in evidence.items()), 'Release receipt does not select the reviewed player'
    p=evidence;get=lambda path:json.loads(subprocess.check_output(['gh','api','repos/'+repo+'/'+path]));route=f"actions/runs/{p['run']}";run=get(route)
    assert run['conclusion']=='success' and run['head_sha']==p['source'] and run['path']=='.github/workflows/1989-mod-studio.yml' and run['head_repository']['full_name']==repo
    comparison=get(f"actions/runs/{p['clockComparison']}");assert (comparison['conclusion'],comparison['head_sha'],comparison['path'])==('success',p['source'],'.github/workflows/1989-intro-restart.yml')
    a,=[a for a in get(route+'/artifacts')['artifacts'] if a['name']=='mod-studio-output' and a['id']==p['artifact']];assert not a['expired'] and a['name']=='mod-studio-output' and a['size_in_bytes']<64<<20
    def digest(f):
        with f.open('rb') as v:return hashlib.file_digest(v,'sha256').hexdigest()
    with tempfile.TemporaryDirectory(dir=os.environ['RUNNER_TEMP']) as td:
        d=Path(td);archive=d/'tested.zip'
        with archive.open('xb') as out:subprocess.run(['gh','api',f"repos/{repo}/actions/artifacts/{a['id']}/zip"],stdout=out,check=True)
        assert 0<archive.stat().st_size<64<<20 and 'sha256:'+digest(archive)==a['digest']
        with zipfile.ZipFile(archive) as z:
            assert z.getinfo('record.json').file_size==len(raw)<128<<10 and z.read('record.json')==raw;r=device;check_player_proof(r)
            assert (r['run'],r['source'],r['manager']['sha256'])==(p['run'],p['source'],p['apkSha256']);summary={}
            for key,n in [('signedGameHUD','signed-fresh.mp4'),('restartGameHUD','signed-restart.mp4')]:
                assert r[key]['recording']==n and 0<z.getinfo(n).file_size<=24<<20;f=d/n;f.write_bytes(z.read(n));assert digest(f)==r['sha256'][n]
                v=analyze_intro(f,ROOT/'checks/results/mobile-1.3.3/catalog-pages/after-tips-15.png');assert 2*15<v['hud']<v['frames'] and v['frames']==r[key]['frames']
                summary[n]=dict(sha256=digest(f),settledHUDFrame=v['hud'],frames=v['frames'],secondsSceneToControl=r[key]['secondsEntryToControl'],pid=r[key]['pid'])
            if p['channel']=='stable':
                # Only the already-reviewed APK goes into the separate compatibility test.
                assert 0<z.getinfo('1989.apk').file_size==r['manager']['bytes']<16<<20
                b=z.read('1989.apk');assert hashlib.sha256(b).hexdigest()==p['apkSha256']==r['sha256']['1989.apk']
                (Path(os.environ['RUNNER_TEMP'])/'reviewed-player.apk').write_bytes(b)
            print('::notice title=Installed game recordings::'+json.dumps(summary,separators=(',',':')))
    with Path(os.environ['GITHUB_OUTPUT']).open('a') as out:
        print('previous_tag=1989-player-v'+previous,file=out)
        print('stable='+str(p['channel']=='stable').lower(),file=out)
        # The previous 26.22 selection stalled intermittently after Android Update.
        # Keep each full, fresh-device run and its own artifact; never stitch stages.
        print('game_replays='+json.dumps(['','-repeat'] if edition_code(version)>=26022 else ['']),file=out)
if __name__=='__main__':main()
