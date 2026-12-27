#!/usr/bin/env bash
# Test package only; no game or player key, code, or resource in this app.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd); tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
sdk="$ANDROID_HOME/platforms/android-35/android.jar"; tools="$ANDROID_HOME/build-tools/35.0.0"
mkdir -p "$tmp/classes" "$tmp/dex"
javac --release 8 -classpath "$sdk" -d "$tmp/classes" "$src/HeldGesture.java"
jar cf "$tmp/own.jar" -C "$tmp/classes" .
"$tools/d8" --min-api 34 --lib "$sdk" --output "$tmp/dex" "$tmp/own.jar"
"$tools/aapt2" link -I "$sdk" --manifest "$src/AndroidManifest.xml" --min-sdk-version 34 --target-sdk-version 34 -o "$tmp/test.apk"
(cd "$tmp/dex" && zip -q "$tmp/test.apk" classes.dex)
"$tools/zipalign" -f 4 "$tmp/test.apk" "$tmp/aligned.apk"
keytool -genkeypair -noprompt -keystore "$tmp/key.p12" -storetype PKCS12 -storepass android -alias probe -keyalg EC -validity 1 -dname 'CN=Disposable gesture fixture'
"$tools/apksigner" sign --ks "$tmp/key.p12" --ks-pass pass:android --out "$RUNNER_TEMP/input-check.apk" "$tmp/aligned.apk"
