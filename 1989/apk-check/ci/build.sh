#!/usr/bin/env bash
set -euo pipefail
p=1989/apk-check; d="$RUNNER_TEMP/checker"; mkdir -p "$d/out" "$d/assets/mods"
build() { gradle -p "$p" testReleaseUnitTest assembleRelease --no-daemon --console plain > "$d/build.log" 2>&1; }
if ! build; then
    if grep -Eqi 'status code (429|5[0-9]{2})|timed out|connection (reset|closed)' "$d/build.log"; then build || true; fi
    if ! grep -Fq 'BUILD SUCCESSFUL' "$d/build.log"; then
        tail -60 "$d/build.log"; echo "::error title=Checker build::$(grep -Ei 'error:|Could not|timed out|status code' "$d/build.log" | tail -10 | tr '\n' ' ' | cut -c1-2400)"; exit 1
    fi
fi
# Sign only our standalone checker and declaration control with a disposable, checker-only key.
# No manager signing credentials. No operation here takes the selected game's APK as input.
t="$ANDROID_HOME/build-tools/35.0.0"; key="$RUNNER_TEMP/checker-signing.p12"; trap 'rm -f -- "$key"' EXIT
keytool -genkeypair -noprompt -keystore "$key" -storepass ephemeral -keypass ephemeral -alias checker -keyalg RSA -keysize 2048 -validity 3650 -dname 'CN=1989 Playtest Log standalone build'
name=1989-Playtest-Log-1.1.apk
[[ $(find "$p/build/outputs/apk/release" -name '*-unsigned.apk' | wc -l) == 1 ]]; apk=$(find "$p/build/outputs/apk/release" -name '*-unsigned.apk')
"$t/apksigner" sign --ks "$key" --ks-pass pass:ephemeral --out "$d/out/$name" "$apk"
"$t/apksigner" verify --print-certs "$d/out/$name" > "$d/signer.txt"; "$t/aapt" dump badging "$d/out/$name" > "$d/badging.txt"
grep -Fq "package: name='app.buffer.n1989.playtest' versionCode='2' versionName='1.1'" "$d/badging.txt"; grep -Fq "sdkVersion:'28'" "$d/badging.txt"; grep -Fq "targetSdkVersion:'35'" "$d/badging.txt"; ! grep -E '^(uses-permission|application-debuggable)' "$d/badging.txt" || exit 1
# Check what Android would actually install, not only the source manifest.
xml="$d/release-manifest.xml"; analyzer=$(command -v apkanalyzer || find "$ANDROID_HOME/cmdline-tools" -path "*/bin/apkanalyzer" | sort -V | tail -1); "$analyzer" manifest print "$d/out/$name" > "$xml"
python3 - "$xml" <<'PYXML'
import sys,xml.etree.ElementTree as ET
root=ET.parse(sys.argv[1]).getroot();a='{http://schemas.android.com/apk/res/android}';app=root.find('application')
assert not any(n.tag.startswith('uses-permission') for n in root)
assert not any(app.find(k) is not None for k in ('receiver','provider','service','activity-alias'))
assert {(n.get(a+'name'),n.get(a+'exported')) for n in app.findall('activity')}=={('app.buffer.n1989.apkcheck.CheckActivity','true'),('app.buffer.n1989.apkcheck.ReviewActivity','false')}
assert [q.get(a+'name') for q in root.findall('./queries/package')]==['com.OmegaMegaGigalIntel.GrannyLegacy']
PYXML
printf 'name-only test data\n' > "$d/assets/mods/fixture.roto"
"$t/aapt2" link -I "$ANDROID_HOME/platforms/android-35/android.jar" --manifest "$p/ci/fixture-manifest.xml" -A "$d/assets" --min-sdk-version 28 --target-sdk-version 35 --version-code 1 --version-name 1.0 -o "$d/control-unsigned.apk"
"$t/apksigner" sign --ks "$key" --ks-pass pass:ephemeral --out "$d/declared.apk" "$d/control-unsigned.apk"; "$t/apksigner" verify "$d/declared.apk"
rm -f -- "$d/out/$name.idsig"; (cd "$d/out"; sha256sum "$name" > SHA256SUMS.txt)
