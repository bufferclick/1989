#!/usr/bin/env bash
# Arguments: unsigned package, aligned temp path, destination. No keys go into artifacts.
set -euo pipefail
tools="$ANDROID_HOME/build-tools/35.0.0"
ks="$RUNNER_TEMP/granny-signing.p12"
trap 'rm -f "$ks"' EXIT
if [[ -n "${KEYSTORE_BASE64:-}" ]]; then
  printf '%s' "$KEYSTORE_BASE64" | base64 --decode > "$ks"
  : "${KS_PASSWORD:?Missing keystore password}" "${KEY_ALIAS:?Missing key alias}"
  export KEY_PASSWORD="${KEY_PASSWORD:-$KS_PASSWORD}"
  signer='Repository release key'
else
  export KS_PASSWORD="$(openssl rand -hex 24)" KEY_ALIAS=a56preview
  export KEY_PASSWORD="$KS_PASSWORD"
  keytool -genkeypair -noprompt -storetype PKCS12 -keystore "$ks" -storepass:env KS_PASSWORD -alias "$KEY_ALIAS" -keyalg RSA -keysize 3072 -validity 3650 -dname 'CN=Granny Legacy A56 Compatibility Preview'
  signer='Preview key; a differently signed update cannot install over this build. Uninstalling deletes private saves.'
fi
"$tools/zipalign" -P 16 -f 4 "$1" "$2"
"$tools/apksigner" sign --ks "$ks" --ks-pass env:KS_PASSWORD --ks-key-alias "$KEY_ALIAS" --key-pass env:KEY_PASSWORD --out "$3" "$2"
"$tools/zipalign" -c -P 16 4 "$3"
"$tools/apksigner" verify --verbose --print-certs "$3"
"$tools/aapt" dump badging "$3" > "$RUNNER_TEMP/a56-badging"
grep -F "package: name='org.grannypc'" "$RUNNER_TEMP/a56-badging"
grep -F "launchable-activity: name='com.winlator.legacy.GameActivity'" "$RUNNER_TEMP/a56-badging"
grep -F "native-code: 'arm64-v8a'" "$RUNNER_TEMP/a56-badging"
echo "signer=$signer" >> "$GITHUB_OUTPUT"
