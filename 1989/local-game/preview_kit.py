"""Verify the historical side-by-side test locally. This check does not create a download."""
import hashlib
import json
import zipfile
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]


def verify(out):
    version=(ROOT/'1989/mod-studio/version.txt').read_text().strip()
    package=(out.parent/'manager-package').read_text().strip()
    assert package=='app.buffer.n1989.player.preview'+version.replace('.','')
    settings=json.loads((out/'settings-check.json').read_bytes())
    boot=json.loads((out/'boot-check.json').read_bytes())
    manager=out/'1989.apk'
    assert settings['installedPreviewSha256']==hashlib.sha256(manager.read_bytes()).hexdigest()
    assert settings['fullDocumentMatchedAfterColdLaunch'] and settings['unknownKeyRejected'] and settings['purchaseRetained']
    assert boot['installedPlaylist']==[['',2.0]] and boot['installedSplashFlags']==[True,True] and boot['unity']['stockMatches']>=2 and boot['unity']['signedMatches']>=2 and len(boot['scores'])==2 and len(boot['displayed'])>=2
    with zipfile.ZipFile(manager) as apk:
        assert not any(n.lower().endswith(('.roto', '.1989project', '.apk')) for n in apk.namelist())
    print('Verified the isolated preview and its observations. No player or mod distributed.')


if __name__ == '__main__': verify(Path(sys.argv[1]))
