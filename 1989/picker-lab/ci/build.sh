#!/usr/bin/env bash
set -euo pipefail
p=1989/picker-lab; d="$RUNNER_TEMP/picker"; mkdir -p "$d/out"
python3 1989roto/tools/compiler.py "$p/packs/lantern-shift" "$d/out/Lantern-Shift.roto"; cmp "$p/Lantern-Shift.roto" "$d/out/Lantern-Shift.roto"
# The second card is test data only, never part of either APK. Change *both* displayed text and the solution.
cp -R "$p/packs/lantern-shift" "$d/alt"
python3 - "$d/alt" <<'PY'
from pathlib import Path
import json,sys
p=Path(sys.argv[1]);spec=p/'roto.json';m=json.loads(spec.read_text());m.update(id='control.midnight-bell',title='Midnight Bell');spec.write_text(json.dumps(m));card=p/'overlay/menu/lantern.json';j=json.loads(card.read_text());j.update(subtitle='Midnight Bell',order=['Cellar','Loft','Hall']);card.write_text(json.dumps(j));(p/'overlay/menu/subtitle.txt').write_text(j['subtitle'])
PY
python3 1989roto/tools/compiler.py "$d/alt" "$d/Second-Card.roto"
build() { gradle -p "$p" :reader:testReleaseUnitTest :manager:assembleRelease :reader:assembleRelease --console plain --no-daemon > "$d/build.log" 2>&1; }
if ! build; then
  if grep -Eqi 'status code (429|5[0-9]{2})|timed out|connection (reset|closed)' "$d/build.log"; then build || true; fi
  if ! grep -Fq 'BUILD SUCCESSFUL' "$d/build.log"; then
    tail -100 "$d/build.log"
    python3 - "$d/build.log" <<'PYLOG'
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text(errors='replace'); details=s.split('* What went wrong:')[-1].split('* Try:')[0]
errors=[l for l in s.splitlines() if l.startswith('e: ') or 'error:' in l or ' FAILED' in l]
print('::error title=Picker lab build::'+(' | '.join([*errors[:6], *details.strip().splitlines()]))[:3500].replace('%','%25'))
PYLOG
    exit 1
  fi
fi
t="$ANDROID_HOME/build-tools/35.0.0"; key="$d/lab-signing.p12"; trap 'rm -f -- "$key"' EXIT
keytool -genkeypair -noprompt -keystore "$key" -storepass ephemeral -keypass ephemeral -alias lab -keyalg RSA -keysize 2048 -validity 3650 -dname 'CN=1989 document picker lab'
for module in manager reader; do
  if [[ $module == manager ]]; then name=1989-File-Desk; pkg=app.buffer.n1989.fileslab; else name=Lantern-Room; pkg=app.buffer.lanternroom; fi
  unsigned="$p/$module/build/outputs/apk/release/$module-release-unsigned.apk"; out="$d/out/$name.apk"
  "$t/apksigner" sign --ks "$key" --ks-pass pass:ephemeral --out "$out" "$unsigned"; "$t/apksigner" verify --print-certs "$out" > "$d/$module-signer.txt"
  "$t/aapt" dump badging "$out" > "$d/$module-badging.txt"; grep -Fq "package: name='$pkg' versionCode='1' versionName='1.0'" "$d/$module-badging.txt"
  if grep -E '^(uses-permission|application-debuggable)' "$d/$module-badging.txt"; then exit 1; fi
  rm -f -- "$out.idsig"
done
(cd "$d/out" && sha256sum *.apk *.roto > SHA256SUMS.txt)
