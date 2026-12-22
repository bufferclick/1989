#!/usr/bin/env bash
set -euo pipefail
version=$(cat 1989/android/version.txt); [[ "$version" =~ ^([0-9]{2})\.([1-9][0-9]{0,2})$ ]]
code=$((10#${BASH_REMATCH[1]} * 1000 + 10#${BASH_REMATCH[2]})); apk="deliver/1989.$version.apk"
ks="$RUNNER_TEMP/1989.p12"; trap 'rm -f "$ks"' EXIT
if [[ -n "${KEYSTORE_BASE64:-}" ]]; then
  printf '%s' "$KEYSTORE_BASE64" | base64 -d > "$ks"; : "${KS_PASSWORD:?}" "${KEY_ALIAS:?}"; export KEY_PASSWORD="${KEY_PASSWORD:-$KS_PASSWORD}"; signing='Repository release key.'; channel=stable
else
  export KS_PASSWORD="$(openssl rand -hex 24)" KEY_ALIAS=buffer; export KEY_PASSWORD="$KS_PASSWORD"
  keytool -genkeypair -noprompt -storetype PKCS12 -keystore "$ks" -storepass:env KS_PASSWORD -alias "$KEY_ALIAS" -keyalg RSA -keysize 3072 -validity 3650 -dname 'CN=1989 by Buffer'
  channel=preview; signing='One-build signer. A differently signed future APK requires reinstalling; retain original .roto files.'
fi
t="$ANDROID_HOME/build-tools/35.0.0"; mkdir -p deliver
"$t/zipalign" -f 4 1989/android/app/build/outputs/apk/release/app-release-unsigned.apk "$RUNNER_TEMP/aligned.apk"
"$t/apksigner" sign --ks "$ks" --ks-key-alias "$KEY_ALIAS" --ks-pass env:KS_PASSWORD --key-pass env:KEY_PASSWORD --out "$apk" "$RUNNER_TEMP/aligned.apk"
"$t/apksigner" verify --verbose --print-certs "$apk"
"$t/aapt" dump badging "$apk" > "$RUNNER_TEMP/package.txt"
grep -F "name='app.buffer.n1989' versionCode='$code' versionName='$version'" "$RUNNER_TEMP/package.txt"
grep -F "application-label:'1989'" "$RUNNER_TEMP/package.txt"
echo "signer=$signing" >> "$GITHUB_OUTPUT"

echo "version=$version" >> "$GITHUB_OUTPUT"

# The website builder ships this record with the exact APK. Never offer a one-build key as an automatic upgrade.
python3 - "$version" "$code" "$channel" "$apk" <<'PYFEED'
import hashlib,json,sys
from pathlib import Path
v,code,channel,f=sys.argv[1:]; p=Path(f)
d=dict(schema=1,version=v,versionCode=int(code),channel=channel,package="app.buffer.n1989",apk="downloads/"+p.name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
Path("deliver/latest.json").write_text(json.dumps(d,indent=2)+"\n")
PYFEED
echo "channel=$channel" >> "$GITHUB_OUTPUT"
