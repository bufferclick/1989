#!/usr/bin/env bash
set -euo pipefail
s=1989/mod-studio; d="$RUNNER_TEMP/studio"; t="$ANDROID_HOME/build-tools/35.0.0"; mkdir -p "$d/out"
python 1989/wake-lab/recipe.py "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" 1989/title-build/app/src/main/assets/profile.json "$t" "$d/wake.json"
cmp "$d/wake.json" "$s/app/src/main/assets/wake.json"
python 1989roto/tools/compiler.py 1989roto/mods-src/buffers-speedrun "$d/out/Buffers-Speedrun.roto"; cmp "$d/out/Buffers-Speedrun.roto" "$s/app/src/main/assets/Buffers-Speedrun.roto"
cp 1989/mods/Legacy-Granny.roto "$d/out/"
# A second project deliberately competes for all three Speedrun settings. Build through the same
# project backend as the desktop form and keep it in the private test directory, not the manager.
PYTHONPATH=1989roto/tools python - "$d" <<'PYTEST'
from pathlib import Path
import sys,projects
v=projects.new()|projects.seed('1989roto/mods-src/buffers-speedrun');v.update(appName='Morning Review',apkName='MyCoolMod.apk',bundleId='app.buffer.n1989.mods.morning.review',modId='test.morning');projects.build(v,Path(sys.argv[1])/'Morning.roto')
PYTEST
build() { gradle -p 1989/android :app:assembleModstudio --no-daemon --console plain > "$d/compile" 2>&1; }
if ! build; then
 if grep -Eqi 'status code (429|5[0-9]{2})|timed out|connection (reset|closed)' "$d/compile"; then build || :; fi
 if ! grep -Fq 'BUILD SUCCESSFUL' "$d/compile"; then
  tail -90 "$d/compile"; python - "$d/compile" <<'PY'
import sys
s=open(sys.argv[1]).read();a=[r for r in s.splitlines() if r.startswith('e: ') or 'error:' in r or 'defined multiple' in r];a+=s.split('* What went wrong:')[-1].split('* Try:')[0].splitlines();print('::error title=Mod Studio compilation::'+' | '.join(a)[:3500].replace('%','%25'))
PY
  exit 1
 fi
fi
umask 077; ks="$d/studio.p12"; trap 'rm -f -- "$ks"' EXIT
export LOCAL_PASS="$(openssl rand -hex 24)"
keytool -genkeypair -noprompt -storetype PKCS12 -keystore "$ks" -storepass:env LOCAL_PASS -alias studio -keyalg RSA -keysize 3072 -validity 3650 -dname 'CN=1989 Mod Studio Candidate'
a="$d/out/1989-Mod-Studio.apk"; "$t/apksigner" sign --ks "$ks" --ks-pass env:LOCAL_PASS --out "$a" 1989/android/app/build/outputs/apk/modstudio/app-modstudio-unsigned.apk
"$t/apksigner" verify --print-certs "$a"; "$t/aapt" dump badging "$a" > "$d/manager.txt"; grep -F "package: name='app.buffer.n1989.modstudio'" "$d/manager.txt";grep -F "launchable-activity: name='app.buffer.n1989.studio.ModStudio'" "$d/manager.txt"; ! grep -Fq "name='android.permission.INTERNET'" "$d/manager.txt";rm -f "$a.idsig"
