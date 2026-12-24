"""Bundle the matching editable example and compiler for an offline author handoff.
Separate from the playable APK; do not modify the stable guide or publish a release.
"""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
TOOLS=ROOT/'1989roto/tools'
sys.path.insert(0,str(TOOLS))
import projects


def build(output):
    web=ROOT/'1989roto'; project=web/'No-Start-Credits.1989project'
    kit=json.loads((ROOT/'1989/checks/results/mobile-settings/26.14/preview-kit.json').read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        sample=Path(tmp)/'No-Start-Credits.roto'; projects.build(projects.load(project),sample)
        # ZIP compressor versions can differ; verify all package entries and bundle UUID.
        pack=ROOT/'1989/mods/No-Start-Credits.roto'
        with zipfile.ZipFile(sample) as z,zipfile.ZipFile(pack) as ref:
            assert z.comment==ref.comment and z.namelist()==ref.namelist() and all(z.read(k)==ref.read(k) for k in z.namelist())
    files={p.name:p.read_bytes() for p in (pack,ROOT/'1989/mods/Performance-Stats.roto',project)}
    files['AI-Guide.txt']=(web/'Ai knowledge.readme').read_bytes()
    for p in (TOOLS/'compiler.py',TOOLS/'projects.py',web/'mods-src/no-start-credits/roto.json',web/'mods-src/no-start-credits/overlay/start/credits.json'):
        files[p.relative_to(web).as_posix()]=p.read_bytes()
    files['START-HERE.txt']=f'''For a mod that works in the stable player

Give the other AI AI-Guide.txt and your installed edition. Try asking:
“Build [my effect] for 1989 version [my version]. Give me editable source,
a compiled .roto and an in-game test. If the player does not support the
effect, identify the missing interface instead of inventing a file.”

The enclosed AI guide matches stable 26.13. Its live copy is at
https://1989.ro.to/guide/ai/author-prompt.txt .

The example in THIS folder targets the separate 26.14 Android preview.
No Start Credits skips two stock launch credits, not the Unity splash or
Day 1. The only effect file is overlay/start/credits.json with {{"skip":true}}.
Performance Stats uses its existing pack; the preview player supplies the
smaller, half-opacity display. Neither pack is a speedrun conversion.

To rebuild No Start Credits: extract this entire folder, then from it run
  python tools/compiler.py --project No-Start-Credits.1989project rebuilt.roto
Use Python 3.11+ and a new output filename. No game, icon library, network,
new bundle UUID or Windows EXE is required for this project. The 26.13
project editor does NOT know the preview credit slot.

Test it in the side-by-side Android preview, not 26.13:
{kit['kitDownload']}
APK SHA-256: {kit['testedApkSha256']}
Read START-HERE.txt inside that Android download for install, test and
settings import/export. Keep your existing player and game. No APK, save,
signing key or original game media is in this author folder.
'''.encode()
    files['SHA256SUMS.txt']=''.join(f'{hashlib.sha256(b).hexdigest()}  {k}\n' for k,b in sorted(files.items())).encode('ascii')
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for k,b in sorted(files.items()):
            entry=zipfile.ZipInfo(k,(1989,1,1,0,0,0));entry.external_attr=0o100644<<16
            z.writestr(entry,b,compress_type=zipfile.ZIP_DEFLATED)
    print(output,output.stat().st_size,'bytes')


if __name__=='__main__':build(Path(sys.argv[1]))
