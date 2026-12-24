"""Publish only the tested portable Electron program and the reviewed, code-free author files."""
import hashlib,json,os,subprocess,zipfile
from pathlib import Path

REPO='bufferclick/1989';BRANCH='arena/8537d727-captest'
ROOT=Path(__file__).resolve().parents[2];DIST=Path(os.environ['RUNNER_TEMP'])/'electron-release'
VERSION=(ROOT/'1989/mod-studio/version.txt').read_text().strip();TAG='roto-compiler-'+VERSION
def gh(*args):return subprocess.check_output(['gh',*args])
def get(route):return json.loads(gh('api',f'repos/{REPO}/{route}'))
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def public_player():
    """Do not release mods that need an unpublished player, even after a passing device run."""
    edition=json.loads((ROOT/'1989/mod-studio/publish/edition.json').read_text())
    device=json.loads((ROOT/f'1989/checks/results/mod-studio/v{VERSION}/record.json').read_text())
    manager=device['manager'];tag=edition['tag'];stable=edition['channel']=='stable'
    assert stable and tag=='1989-player-v'+VERSION and manager['package']=='app.buffer.n1989.player'
    assert (device['source'],device['run'],manager['versionName'],manager['sha256'])==(edition['source'],edition['run'],VERSION,edition['apkSha256'])
    rel=get('releases/tags/'+tag)
    assert rel['tag_name']==tag and not rel['draft'] and rel['prerelease']==(not stable)
    asset,=[a for a in rel['assets'] if a['name']=='1989.apk']
    assert (asset['state'],asset['size'],asset['digest'],asset['browser_download_url'])==('uploaded',manager['bytes'],'sha256:'+manager['sha256'],f'https://github.com/{REPO}/releases/download/{tag}/1989.apk')
    return device

def main():
    assert (os.environ['GITHUB_REPOSITORY'],os.environ['GITHUB_REF'],os.environ['RUNNER_ENVIRONMENT'])==(REPO,'refs/heads/'+BRANCH,'github-hosted')
    device=public_player()
    edition=json.loads((ROOT/'1989/desktop-release/edition.json').read_text());r=get(f"actions/runs/{edition['run']}");sha=edition['source'];assert (r['head_sha'],r['conclusion'],r['path'],r['head_branch'],r['head_repository']['full_name'])==(sha,'success','.github/workflows/1989-roto-projects.yml',BRANCH,REPO)
    subprocess.run(['git','merge-base','--is-ancestor',sha,'HEAD'],check=True)
    subprocess.run(['git','diff','--exit-code',sha,'HEAD','--','1989roto/desktop','1989roto/tools','pc-builder/requirements-win.lock','.github/workflows/1989-roto-projects.yml'],check=True)
    a,=get(f"actions/runs/{r['id']}/artifacts")['artifacts'];assert not a['expired'] and (a['id'],a['name'],a['digest'])==(edition['artifact'],'electron-roto-windows-x64',edition['archiveDigest']) and a['size_in_bytes']<=220*1024**2
    DIST.mkdir();zfile=DIST/'tested.zip'
    with zfile.open('xb') as out:subprocess.run(['gh','api',f"repos/{REPO}/actions/artifacts/{a['id']}/zip"],stdout=out,check=True)
    assert 'sha256:'+digest(zfile)==a['digest'];exe=DIST/'roto-mod-compiler.exe'
    with zipfile.ZipFile(zfile) as z:
        assert sorted(z.namelist())==['From-EXE.roto','compiler.png',exe.name] and 32*1024**2<z.getinfo(exe.name).file_size<=220*1024**2
        import shutil
        with z.open(exe.name) as data,exe.open('xb') as out:shutil.copyfileobj(data,out,1024*1024)
    with exe.open('rb') as f:assert f.read(2)==b'MZ'
    guide=DIST/'AI-Guide.txt';guide.write_bytes((ROOT/'1989roto/Ai knowledge.readme').read_bytes());assert ('Edition '+VERSION).encode() in guide.read_bytes()
    sys_path=ROOT/'1989roto/tools';import sys;sys.path.insert(0,str(sys_path));from catalogue import release
    import shutil
    rows=json.loads((ROOT/'1989roto/web/src/mod-releases.json').read_text());files=[exe,guide];ids=set()
    for name in ('Fast-Intro','Performance-Stats','No-Start-Credits'):
        pack=DIST/(name+'.roto');shutil.copyfile(ROOT/'1989/mods'/pack.name,pack)
        old=ROOT/'1989/mod-studio/ci/fixtures'/(name+'-26.12.roto');row=release(pack,[old] if old.exists() else [],TAG)
        if name!='Fast-Intro':row['requiresPlayer']=VERSION
        assert row in rows and row['bundleId'] not in ids and device['sha256'][pack.name]==row['sha256'];ids.add(row['bundleId']);files.append(pack)
    sums=DIST/'SHA256SUMS.txt';sums.write_text(''.join(f'{digest(f)}  {f.name}\n' for f in files));files.append(sums)
    assert not any(v['ref']=='refs/tags/'+TAG for v in get('git/matching-refs/tags/'+TAG)),'Already released; refusing replacement'
    notes=f"""Offline Windows x64 project editor and three released mods for stable player {VERSION}. Fast Intro 3.2 retains scoped intro/restart playback. Performance Stats 1.2 keeps the meter family ID: update the player, update the mod, then re-sign and install to see its smaller 50%-opaque display. No Start Credits 1.0 skips the two game credit slides, not the Unity splash. No game APK or keys included. [Device checks](https://github.com/{REPO}/actions/runs/{device['run']}) · [Windows compiler checks](https://github.com/{REPO}/actions/runs/{r['id']})."""
    gh('release','create',TAG,*map(str,files),'--repo',REPO,'--target',os.environ['GITHUB_SHA'],'--latest=false','--title',f'ROTO Compiler {VERSION} · Electron for Windows x64','--notes',notes)
    rel=get('releases/tags/'+TAG);assert not rel['draft'] and len(rel['assets'])==len(files)
    for f in files:
        asset,=[a for a in rel['assets'] if a['name']==f.name];url=f'https://github.com/{REPO}/releases/download/{TAG}/{f.name}'
        assert (asset['browser_download_url'],asset['state'],asset['size'],asset['digest'])==(url,'uploaded',f.stat().st_size,'sha256:'+digest(f));back=DIST/'readback'
        subprocess.run(['curl','--fail','--silent','--show-error','--location','--proto','=https','--proto-redir','=https','--max-filesize',str(f.stat().st_size),'--max-time','180','--retry','2','--output',str(back),url],check=True)
        assert digest(back)==digest(f);print('::notice title=Verified compiler release::'+f'{f.name} {f.stat().st_size} {digest(f)}',flush=True)

if __name__=='__main__':main()
