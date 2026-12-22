#!/usr/bin/env bash
set -euo pipefail
ks="$RUNNER_TEMP/1989.p12"; trap 'rm -f "$ks"' EXIT
if [[ -n "${KEYSTORE_BASE64:-}" ]]; then
  printf '%s' "$KEYSTORE_BASE64" | base64 -d > "$ks"; : "${KS_PASSWORD:?}" "${KEY_ALIAS:?}"; export KEY_PASSWORD="${KEY_PASSWORD:-$KS_PASSWORD}"; signing='Repository release key'
else
  export KS_PASSWORD="$(openssl rand -hex 24)" KEY_ALIAS=buffer; export KEY_PASSWORD="$KS_PASSWORD"
  keytool -genkeypair -noprompt -storetype PKCS12 -keystore "$ks" -storepass:env KS_PASSWORD -alias "$KEY_ALIAS" -keyalg RSA -keysize 3072 -validity 3650 -dname 'CN=1989 by Buffer'
  signing='One-build signer. A differently signed future APK requires reinstalling; retain original .roto files.'
fi
t="$ANDROID_HOME/build-tools/35.0.0"; mkdir -p deliver
"$t/zipalign" -f 4 1989/android/app/build/outputs/apk/release/app-release-unsigned.apk "$RUNNER_TEMP/aligned.apk"
"$t/apksigner" sign --ks "$ks" --ks-key-alias "$KEY_ALIAS" --ks-pass env:KS_PASSWORD --key-pass env:KEY_PASSWORD --out deliver/1989.26.1.apk "$RUNNER_TEMP/aligned.apk"
"$t/apksigner" verify --verbose --print-certs deliver/1989.26.1.apk
"$t/aapt" dump badging deliver/1989.26.1.apk > "$RUNNER_TEMP/package.txt"
grep -F "name='app.buffer.n1989' versionCode='26001' versionName='26.1'" "$RUNNER_TEMP/package.txt"
grep -F "application-label:'1989'" "$RUNNER_TEMP/package.txt"
echo "signer=$signing" >> "$GITHUB_OUTPUT"
