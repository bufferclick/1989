"""Verify the historical side-by-side test locally. This check does not create a download."""
import hashlib
import json
import zipfile
import sys
from pathlib import Path



def verify(out):
    package=(out.parent/'manager-package').read_text().strip()
    assert package=='app.buffer.n1989.player.rehearsal'
    settings=json.loads((out/'settings-check.json').read_bytes())
    boot=json.loads((out/'boot-check.json').read_bytes())
    assert (settings['edition'],settings['run'],settings['source'])==(boot['edition'],boot['run'],boot['source'])
    if tuple(map(int,boot['edition'].split('.'))) >= (26,22):
        early=boot['coldObservations']['signedWithoutStats']['nativeFirstPlay'];late=settings['postExportFirstPlay']
        assert early['pid']>0 and late['pid']>0 and early['pid']!=late['pid'] and late['events']==early['events']
        stats=boot['coldObservations']['signed']['statsFirstPlay'];output=stats['output']
        assert stats['pid']>0 and 0<output['first']<output['asked']<output['afterReply']
    manager=out/'1989.apk'
    assert settings['installedFixtureSha256']==hashlib.sha256(manager.read_bytes()).hexdigest()
    assert settings['fullDocumentMatchedAfterColdLaunch'] and settings['unknownKeyRejected'] and settings['purchaseRetained']
    assert len(boot['installedPlaylist'])==1 and boot['installedPlaylist'][0][0]=='' and abs(boot['installedPlaylist'][0][1]-.04)<1e-6 and boot['installedSplashFlags']==[True,True] and boot['unity']['stockMatches']>=2 and boot['unity']['signedFrames']>0 and boot['unity']['signedMatches']==0 and boot['withoutStats']['signedMatches']==0 and boot['builtInWithZeroMods'] and boot['emulatedBatteryC']==[31.6,35.7] and len(boot['scores'])==2 and len(boot['displayed'])>=2
    with zipfile.ZipFile(manager) as apk:
        assert not any(n.lower().endswith(('.roto', '.1989project', '.apk')) for n in apk.namelist())
    print('Verified the isolated device fixture and its observations. No player or mod distributed.')


if __name__ == '__main__': verify(Path(sys.argv[1]))
