#!/usr/bin/env bash
set +x
set -euo pipefail
umask 077
v=$(cat 1989/mod-studio/version.txt); d="$RUNNER_TEMP/studio"; t="$ANDROID_HOME/build-tools/35.0.0"; key="$d/private-player.p12"; trap 'rm -f -- "$key"' EXIT
if (( $# == 0 )); then
  [[ -n "${PLAYER_SIGNING:-}" ]] || { echo 'Stable player signing identity missing. No APK signed.' >&2; exit 1; }
  export STORE_PASS=$(jq -er '.password|strings|select(length>=12)' <<<"$PLAYER_SIGNING")
  jq -er '.store|strings|select(length>0)' <<<"$PLAYER_SIGNING" | base64 -d > "$key"
  alias=$(jq -er '.alias|select(.=="player")' <<<"$PLAYER_SIGNING");unset PLAYER_SIGNING; pkg=app.buffer.n1989.player
else
  [[ $# == 1 && $1 == --device-test-only && -z "${PLAYER_SIGNING:-}" ]] || { echo 'Invalid test signing mode' >&2; exit 2; }
  export STORE_PASS="$(openssl rand -hex 24)"; alias=fixture;pkg=app.buffer.n1989.player.rehearsal
  keytool -genkeypair -noprompt -keystore "$key" -storetype PKCS12 -storepass:env STORE_PASS -alias "$alias" -keyalg RSA -keysize 3072 -validity 3650 -dname 'CN=Non-shipping Android device test'
fi
a="$d/out/1989.apk"; "$t/aapt" dump badging "$d/player-unsigned.apk" > "$d/manager.txt"
grep -F "package: name='$pkg'" "$d/manager.txt" | grep -F "versionName='$v'";grep -Fx "application-label:'1989'" "$d/manager.txt"
for perm in INTERNET REQUEST_INSTALL_PACKAGES; do grep -F "name='android.permission.$perm'" "$d/manager.txt"; done
if grep -Eq 'MANAGE_EXTERNAL_STORAGE|WRITE_EXTERNAL_STORAGE|READ_EXTERNAL_STORAGE' "$d/manager.txt"; then exit 1; fi
"$t/apksigner" sign --ks "$key" --ks-key-alias "$alias" --ks-pass env:STORE_PASS --out "$a" "$d/player-unsigned.apk"; "$t/apksigner" verify --verbose --print-certs "$a"; rm -f "$a.idsig"
echo "$pkg" > "$d/manager-package"; if unzip -Z1 "$a" | grep -Ei '\.(roto|keystore|p12|jks)$' ; then exit 1; fi
