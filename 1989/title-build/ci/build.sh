#!/usr/bin/env bash
set -euo pipefail
p=1989/title-build; d="$RUNNER_TEMP/title"; mkdir -p "$d/out" "$p/app/src/main/assets"
if test -f "$p/app/src/main/assets/profile.json"; then cmp "$p/app/src/main/assets/profile.json" "$RUNNER_TEMP/profile.json"; else cp "$RUNNER_TEMP/profile.json" "$p/app/src/main/assets/profile.json"; fi
cp 1989/mods/Legacy-Granny.roto "$d/out"
cp -r 1989roto/mods-src/legacy-granny "$d/second"
python3 - "$d/second" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]); spec=p/'roto.json';j=json.loads(spec.read_text());j.update(id='test.north-window',title='North Window');spec.write_text(json.dumps(j));(p/'overlay/menu/subtitle.txt').write_text('North Window')
PY
python3 1989roto/tools/compiler.py "$d/second" "$d/North-Window.roto"
build() { gradle -p 1989/android :app:assembleTitlebuilder --no-daemon --console plain > "$d/compile" 2>&1; }
if ! build; then
  if grep -Eqi 'status code (429|5[0-9]{2})|timed out|connection (reset|closed)' "$d/compile"; then build || :; fi
  if ! grep -Fq 'BUILD SUCCESSFUL' "$d/compile"; then
    tail -80 "$d/compile"
    python3 - "$d/compile" <<'PY'
import sys
s=open(sys.argv[1]).read();a=[r for r in s.splitlines() if r.startswith('e: ') or 'error:' in r or 'defined multiple' in r];a+=s.split('* What went wrong:')[-1].split('* Try:')[0].splitlines();print('::error title=Title Builder compilation::'+' | '.join(a)[:3500].replace('%','%25'))
PY
    exit 1
  fi
fi
t="$ANDROID_HOME/build-tools/35.0.0"; ks="$d/manager.p12"; trap 'rm -f -- "$ks"' EXIT
export LOCAL_PASS="$(openssl rand -hex 24)"; umask 077
keytool -genkeypair -noprompt -storetype PKCS12 -keystore "$ks" -storepass:env LOCAL_PASS -alias titlebuilder -keyalg RSA -keysize 3072 -validity 3650 -dname 'CN=1989 Title Builder Candidate'
a="$d/out/1989-Title-Builder.apk"; "$t/apksigner" sign --ks "$ks" --ks-pass env:LOCAL_PASS --out "$a" 1989/android/app/build/outputs/apk/titlebuilder/app-titlebuilder-unsigned.apk
"$t/apksigner" verify --verbose --print-certs "$a"; "$t/aapt" dump badging "$a" > "$d/manager-info.txt"; grep -F "package: name='app.buffer.n1989.titlebuilder'" "$d/manager-info.txt"; rm -f -- "$a.idsig"
