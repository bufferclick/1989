"""Build the offline source volume from immutable, allowlisted Git blobs, never from a phone or an APK."""
import argparse, base64, hashlib, json, subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
REV='41596b4234dfe443c91f16c402dbfb541b634d52'
BOOK=ROOT/'1989roto/web/handbook'

# Production source sets, not cache/build outputs or credentials. Do not package a
# Release checkout, game assets, generated recipes, vendor libraries or signing stores.
SETS=[('player','1989 Android: manager, player, library and game builder',[
    '1989/android/app/src/main', '1989/android/app/src/distribution',
    '1989/title-build/app/src/main','1989/mod-studio/app/src/main',
    '1989/performance-lab/android/src','1989/performance-lab/android/compile-only',
    '1989/android/build.gradle.kts','1989/android/app/build.gradle.kts','1989/android/settings.gradle.kts'],
    {'.kt','.java','.aidl','.xml','.kts'}),
    ('author','1989 authoring, assembly and release-format tools',[
    '1989roto/tools/compiler.py','1989roto/tools/projects.py','1989roto/tools/catalogue.py',
    '1989roto/desktop/main.cjs','1989roto/desktop/preload.cjs','1989roto/desktop/ui/studio.js','1989roto/desktop/ui/index.html','1989roto/desktop/ui/studio.css',
    '1989/wake-lab/recipe.py','1989/title-build/tools/scene.py','1989/world-settings/fields.py','1989/world-settings/render_budget.py','1989/world-settings/boot_logos.py',
    '1989/intro-lab/survey.py','1989/intro-lab/markers.py','1989/intro-lab/player_recipe.py','1989/intro-lab/bundle.py',
    '1989/spawn-lab/selector.py','1989/spawn-build/player_recipe.py','1989/spawn-build/splices.py','1989/spawn-build/positions.py',
    '1989/local-game/portable_keys.py','1989/skin-studio/skin_recipe.py','1989/control-studio/hud_recipe.py','1989/host/unity/Assets/1989'],
    {'.py','.cs','.cjs','.js','.css','.html'}),
    ('game-editor','Live HUD integration for the editable Unity game (source, not the stock APK)',
    ['1989/host/unity-samples/BetterControls'],{'.cs','.asmdef','.md'}),
    ('pc-overlay','Historical PC v1.0.3: complete maintained Unity source overlay, installer and contract fixtures (not the Mobile game)',
    ['original-port/unity','original-port/android/OriginalPortDiagnostics.cs','original-port/ci/OriginalPortCIBuild.cs'],{'.cs','.inc','.py'}),
    ('host-integrations','Game-owner integration: UI, skin authoring, runtime and host tests',
    ['1989/host/unity-samples/Textures','1989/host/unity-samples/PauseRewards','1989/host/unity/Assets/Plugins/Android'],{'.cs','.java','.py','.asmdef','.md'}),
    ('authored-projects','Every authored pack: project metadata and data-only payloads',
    ['1989roto/mods-src', '1989roto/Better-Controls.1989project', '1989roto/Fast-Intro.1989project',
     '1989roto/Granny-Spawn-Selector.1989project','1989roto/GrannyOptimized.1989project','1989roto/No-Start-Credits.1989project','1989roto/TEXTURES.1989project'],{'.1989project','.json','.txt'}),
    ('native-prototype','Separate Rust gameplay prototype (NOT stock Mobile or recovered Unity code)',
    ['native/src','native/Cargo.toml'],{'.rs','.wgsl','.toml'})]


def volume():
    result=[];seen=set();art=[]
    for key,title,paths,suffixes in SETS:
        raw=subprocess.check_output(['git','ls-tree','-rz','--full-tree',REV,'--',*paths],cwd=ROOT)
        files=[]
        for entry in raw.split(b'\0'):
            if not entry:continue
            head,name=entry.split(b'\t');path=name.decode();mode,kind,oid=head.decode().split()
            if key=='authored-projects' and path.endswith('.png'):
                assert mode=='100644' and path.startswith('1989roto/mods-src/')
                raw=subprocess.check_output(['git','cat-file','blob',oid],cwd=ROOT)
                assert raw.startswith(b'\x89PNG\r\n\x1a\n') and 0<len(raw)<=320*1024
                art.append(dict(path=path,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode('ascii')))
                continue
            if Path(path).suffix not in suffixes:continue
            assert mode in ('100644','100755') and kind=='blob' and path not in seen
            data=subprocess.check_output(['git','cat-file','blob',oid],cwd=ROOT);body=data.decode('utf-8')
            assert b'\0' not in data and len(data)<180000 and '-----BEGIN PRIVATE KEY-----' not in body
            seen.add(path);files.append(dict(path=path,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),body=body))
        assert files;result.append(dict(key=key,title=title,files=files))
    return dict(schema=1,revision=REV,groups=result,art=art)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args()
    v=volume();raw=(json.dumps(v,ensure_ascii=False,separators=(',',':'))+'\n').encode();f=BOOK/'source-volume.json'
    if a.check:assert f.read_bytes()==raw,'Source volume differs from pinned Git blobs'
    else:f.write_bytes(raw)
    for g in v['groups']:print(g['title'],len(g['files']),'files,',sum(f['bytes'] for f in g['files']),'bytes')
