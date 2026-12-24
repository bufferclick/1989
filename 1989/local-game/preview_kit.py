"""Collect only the exact, independently signed preview manager and its tested packs.
No game APK, signing credentials, audit instrumentation, settings dump or stable publication.
Run after both Android checks on the same installation.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
PACKS=('No-Start-Credits','Performance-Stats','Pocket-Menu')


def collect(out, dest):
    version=(ROOT/'1989/mod-studio/version.txt').read_text().strip()
    package=(out.parent/'manager-package').read_text().strip()
    assert version=='26.14' and package=='app.buffer.n1989.player.preview2614'
    settings=json.loads((out/'settings-check.json').read_bytes())
    boot=json.loads((out/'boot-check.json').read_bytes())
    manager=out/'1989.apk'
    assert settings['installedPreviewSha256']==hashlib.sha256(manager.read_bytes()).hexdigest()
    assert settings['fullDocumentMatchedAfterColdLaunch'] and settings['unknownKeyRejected'] and settings['purchaseRetained']
    assert boot['installedPlaylist']==[['',2.0]] and len(boot['scores'])==2 and len(boot['displayed'])>=2
    dest.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(manager,dest/'1989-26.14-preview.apk')
    for pack in PACKS:
        name=pack+'.roto'
        assert (out/name).read_bytes()==(ROOT/'1989/mods'/name).read_bytes()
        shutil.copyfile(out/name,dest/name)
    shutil.copyfile(ROOT/'1989/local-game/PREVIEW.txt',dest/'START-HERE.txt')
    for name in ('boot-check.json','settings-check.json'):
        shutil.copyfile(out/name,dest/name)
    sums=''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in sorted(dest.iterdir()))
    (dest/'SHA256SUMS.txt').write_text(sums,encoding='ascii')
    print('::notice title=Tested side-by-side preview::'+package+' '+settings['installedPreviewSha256'])


if __name__=='__main__':collect(Path(sys.argv[1]),Path(sys.argv[2]))
