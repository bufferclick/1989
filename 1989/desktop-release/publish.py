"""Publish only the tested portable Electron program and the reviewed, code-free author files."""
import hashlib,json,os,subprocess,zipfile
from pathlib import Path

REPO='bufferclick/1989';BRANCH='arena/8537d727-captest';TAG='roto-compiler-26.12'
ROOT=Path(__file__).resolve().parents[2];DIST=Path(os.environ['RUNNER_TEMP'])/'electron-release'
def gh(*args):return subprocess.check_output(['gh',*args])
def get(route):return json.loads(gh('api',f'repos/{REPO}/{route}'))
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def public_player():
    """Do not release mods that need an unpublished player, even after a passing device run."""
    edition=json.loads((ROOT/'1989/mod-studio/publish/edition.json').read_text())
    device=json.loads((ROOT/'1989/checks/results/mod-studio/v26.12/record.json').read_text())
    manager=device['manager'];tag=edition['tag'];stable=edition['channel']=='stable'
    assert edition['channel'] in ('stable','preview') and tag==('1989-player-v' if stable else '1989-player-preview-v')+'26.12'
    assert (device['source'],device['run'],manager['versionName'],manager['sha256'])==(edition['source'],edition['run'],'26.12',edition['apkSha256'])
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
    guide=DIST/'AI-Guide.txt';guide.write_bytes((ROOT/'1989roto/Ai knowledge.readme').read_bytes());assert b'Edition 26.12' in guide.read_bytes()
    pack=DIST/'Fast-Intro.roto';pack.write_bytes((ROOT/'1989/mods/Fast-Intro.roto').read_bytes())
    with zipfile.ZipFile(pack) as z:
        m=json.loads(z.read('manifest.json'));assert (m['id'],m['title'],m['version'],m['creator'])==('buffer.speedrun','Fast Intro mod','3.1','bufferclick') and json.loads(z.read('overlay/player/intro.json'))=={'scale':20} and set(z.namelist())=={'manifest.json','overlay/player/intro.json','overlay/app/export.json','overlay/app/icon.png'} and z.testzip() is None
    stats=DIST/'Performance-Stats.roto';stats.write_bytes((ROOT/'1989/mods'/stats.name).read_bytes())
    with zipfile.ZipFile(stats) as z:
        m=json.loads(z.read('manifest.json'));assert set(z.namelist())=={'manifest.json','overlay/hud/performance.json'} and json.loads(z.read('overlay/hud/performance.json'))=={'enabled':True} and (m['creator'],m['id'],m['version'])==('bufferclick','buffer.performance-stats','1.0') and z.testzip() is None
    files=[exe,pack,stats,guide];sums=DIST/'SHA256SUMS.txt';sums.write_text(''.join(f'{digest(f)}  {f.name}\n' for f in files));files.append(sums)
    assert not any(v['ref']=='refs/tags/'+TAG for v in get('git/matching-refs/tags/'+TAG)),'Already released; refusing replacement'
    assert device['sha256'][stats.name]==digest(stats) and device['sha256'][pack.name]==digest(pack) and device['signedGameHUD']['pid']==device['restartGameHUD']['pid'] and device['resumeKeptClock']
    notes=f'''Offline Windows x64 Electron project editor; open a source folder, save/reopen .1989project, then Build .roto. Includes the AI author guide and Performance Stats (displayed FPS and milliseconds per frame) and Fast Intro mod v3.1 for Android 1989 26.12+. It applies the 20× simulation clock in the loaded intro, re-arms on Pause → Restart Run, and restores normal play at the HUD. Does not accelerate loading I/O or guarantee a 20× wall-clock reduction. Keep your old 1989 installation; remove the old mod entry from the library before importing v3.1. On the software-rendered emulator, the paced intro still presented very few frames; a faster handoff is not a high-FPS guarantee. [Player-built game and restart checks](https://github.com/{REPO}/actions/runs/{device['run']}). [Windows editor checks](https://github.com/{REPO}/actions/runs/{r['id']}).'''
    gh('release','create',TAG,*map(str,files),'--repo',REPO,'--target',os.environ['GITHUB_SHA'],'--latest=false','--title','ROTO Compiler 26.12 · Electron for Windows x64','--notes',notes)
    rel=get('releases/tags/'+TAG);assert not rel['draft'] and len(rel['assets'])==len(files)
    for f in files:
        asset,=[a for a in rel['assets'] if a['name']==f.name];url=f'https://github.com/{REPO}/releases/download/{TAG}/{f.name}'
        assert (asset['browser_download_url'],asset['state'],asset['size'],asset['digest'])==(url,'uploaded',f.stat().st_size,'sha256:'+digest(f));back=DIST/'readback'
        subprocess.run(['curl','--fail','--silent','--show-error','--location','--proto','=https','--proto-redir','=https','--max-filesize',str(f.stat().st_size),'--max-time','180','--retry','2','--output',str(back),url],check=True)
        assert digest(back)==digest(f);print('::notice title=Verified compiler release::'+f'{f.name} {f.stat().st_size} {digest(f)}',flush=True)

if __name__=='__main__':main()
