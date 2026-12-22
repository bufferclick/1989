"""Compare the actual signed APK's on-open status with public releases, not the rehearsal server."""
import json, os, time
from pathlib import Path
import preview as ui

public=os.environ['EXPECTED_PUBLISHED_EDITION']; installed=Path('1989/android/version.txt').read_text().strip()
expected=('Up to date · v'+installed if public==installed else f'Installed v{installed} · latest published v{public}')
# preview.py has just installed the signed APK on a clean emulator and opened it for the first time.
end=time.monotonic()+65; found=None
while time.monotonic()<end:
    nodes=ui.tree();found=next((n for n in nodes if ui.in_pkg(n,ui.PKG) and n.get('text','') in (expected,expected+' (preview)')),None)
    if found is not None:break
    if any(ui.in_pkg(n,ui.PKG) and 'Update check unavailable' in n.get('text','') for n in nodes):break
if found is None:raise RuntimeError('Published version not confirmed on device: '+str(ui.labels(nodes))[:1600])
out=Path('deliver/update-check');out.mkdir(exist_ok=True,parents=True);msg=found.get('text');(out/'signed-manager.png').write_bytes(ui.adb('exec-out','screencap','-p'));(out/'live.json').write_text(json.dumps({'package':ui.PKG,'installed':installed,'published':public,'status':msg,'releaseSource':'GitHubManager','firstEntryAfterFreshInstall':True},indent=2)+'\n');print('::notice title=Live manager release check::'+msg)
