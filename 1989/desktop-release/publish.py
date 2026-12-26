"""Publish only the tested portable Electron program and the reviewed, code-free author files."""
import json,os,subprocess
from windows_candidate import BRANCH,EXE,REPO,digest,get,stage_windows
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];DIST=Path(os.environ['RUNNER_TEMP'])/'electron-release'
VERSION='.'.join(json.loads((ROOT/'1989roto/desktop/package.json').read_bytes())['version'].split('.')[:2]);TAG='roto-compiler-'+VERSION
def gh(*args):return subprocess.check_output(['gh',*args])
def public_player():
    """Do not release mods that need an unpublished player, even after a passing device run."""
    receipt=json.loads((ROOT/f'1989/checks/results/mod-studio/v{VERSION}/publication.json').read_bytes())
    device=json.loads((ROOT/f'1989/checks/results/mod-studio/v{VERSION}/record.json').read_bytes())
    manager=device['manager'];tag='1989-player-v'+VERSION
    assert manager['package']=='app.buffer.n1989.player' and manager['versionName']==VERSION and receipt['feed']['sha256']==manager['sha256']
    rel=get('releases/tags/'+tag)
    assert rel['tag_name']==tag and not rel['draft'] and not rel['prerelease']
    asset,=[a for a in rel['assets'] if a['name']=='1989.apk']
    assert (asset['state'],asset['size'],asset['digest'],asset['browser_download_url'])==('uploaded',manager['bytes'],'sha256:'+manager['sha256'],f'https://github.com/{REPO}/releases/download/{tag}/1989.apk')
    record,=[a for a in rel['assets'] if a['name']=='latest.json']
    assert record['state']=='uploaded' and all(record[k]==v for k,v in receipt['assets']['latest.json'].items())
    return device

def player_batch(exe,checked):
    device=public_player()
    guide=DIST/'AI-Guide.txt';guide.write_bytes((ROOT/'1989roto/Ai knowledge.readme').read_bytes());assert ('Edition '+VERSION).encode() in guide.read_bytes()
    sys_path=ROOT/'1989roto/tools';import sys;sys.path.insert(0,str(sys_path));from catalogue import release
    import shutil
    rows=json.loads((ROOT/'1989roto/web/src/mod-releases.json').read_text());files=[exe,guide];ids=set()
    for name in ('Fast-Intro','Performance-Stats','No-Start-Credits','Granny-Spawn-Selector'):
        pack=DIST/(name+'.roto');shutil.copyfile(ROOT/'1989/mods'/pack.name,pack)
        old=ROOT/'1989/mod-studio/ci/fixtures'/(name+'-26.12.roto');row=release(pack,[old] if old.exists() else [],TAG)
        if name!='Fast-Intro':row['requiresPlayer']='26.15' if name=='Granny-Spawn-Selector' else '26.14'
        if name=='Granny-Spawn-Selector':
            review=json.loads((ROOT/f'1989/checks/results/mod-studio/v{VERSION}/release-selector.json').read_bytes())
            assert review['playerSha256']==device['manager']['sha256'] and review['run']==device['run'] and review['sha256']==row['sha256']
        else:assert device['sha256'][pack.name]==row['sha256']
        assert row in rows and row['bundleId'] not in ids;ids.add(row['bundleId']);files.append(pack)
    notes=f"""The Windows x64 EXE is the standalone offline project editor. No mods are bundled with it. The [mods site](https://1989.ro.to/mods/) links each optional `.roto` as a separate download for stable player {VERSION}. Fast Intro 3.2 retains scoped intro/restart playback. Granny Spawn Selector 1.1 adds four rooms in Options and the 1-4 library icon. Performance Stats remains v1.2: re-sign with player 26.15+ to move the meter two pixels right, keeping its size and opacity. No Start Credits 1.0 skips the two game credit slides, not the Unity splash. No game APK or keys included. [Device checks](https://github.com/{REPO}/actions/runs/{device['run']}) · [Windows compiler checks](https://github.com/{REPO}/actions/runs/{checked['windowsRun']})."""
    return files,notes

def main():
    assert (os.environ['GITHUB_REPOSITORY'],os.environ['GITHUB_REF'],os.environ['RUNNER_ENVIRONMENT'])==(REPO,'refs/heads/'+BRANCH,'github-hosted')
    edition=json.loads((ROOT/'1989/desktop-release/edition.json').read_text())
    checked=stage_windows(edition,DIST);exe=DIST/EXE
    # A tested Windows job is not enough: select the exact portable EXE checked before publication.
    reviewed=json.loads((ROOT/f'1989/checks/results/compiler/{VERSION}/readback.json').read_bytes())
    assert all(reviewed[k]==v for k,v in checked.items()), 'Portable editor differs from the reviewed archive'
    # An editor-only maintenance release must not reissue mod families or change the player.
    if VERSION=='26.16':
        files=[exe]
        notes=f"The Windows x64 project editor no longer displays an edition badge in its header. The mod's editable Version field is unchanged. No mods or game files are included. [Packaged editor test](https://github.com/{REPO}/actions/runs/{checked['windowsRun']})."
    else:
        files,notes=player_batch(exe,checked)
    sums=DIST/'SHA256SUMS.txt';sums.write_text(''.join(f'{digest(f)}  {f.name}\n' for f in files));files.append(sums)
    assert not any(v['ref']=='refs/tags/'+TAG for v in get('git/matching-refs/tags/'+TAG)),'Already released; refusing replacement'
    assert get('git/ref/heads/'+BRANCH)['object']['sha']==os.environ['GITHUB_SHA'], 'Superseded publishing commit; no release created'
    gh('release','create',TAG,*map(str,files),'--repo',REPO,'--target',os.environ['GITHUB_SHA'],'--latest=false','--title',f'ROTO Compiler {VERSION} · Electron for Windows x64','--notes',notes)
    rel=get('releases/tags/'+TAG);assert not rel['draft'] and len(rel['assets'])==len(files)
    for f in files:
        asset,=[a for a in rel['assets'] if a['name']==f.name];url=f'https://github.com/{REPO}/releases/download/{TAG}/{f.name}'
        assert (asset['browser_download_url'],asset['state'],asset['size'],asset['digest'])==(url,'uploaded',f.stat().st_size,'sha256:'+digest(f));back=DIST/'readback'
        subprocess.run(['curl','--fail','--silent','--show-error','--location','--proto','=https','--proto-redir','=https','--max-filesize',str(f.stat().st_size),'--max-time','180','--retry','2','--output',str(back),url],check=True)
        assert digest(back)==digest(f);print('::notice title=Verified compiler release::'+f'{f.name} {f.stat().st_size} {digest(f)}',flush=True)

if __name__=='__main__':main()
