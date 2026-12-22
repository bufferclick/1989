#!/usr/bin/env bash
# Disposable emulator only. A manifest-only launcher fixture exercises normal discovery and
# signer confirmation. It is not Granny: Legacy, cannot load overlays and is never shipped.
set -euo pipefail
work=$(mktemp -d "$RUNNER_TEMP/1989-fixture.XXXXXX"); trap 'rm -rf -- "$work"' EXIT
t="$ANDROID_HOME/build-tools/35.0.0"
cat > "$work/AndroidManifest.xml" <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="app.buffer.n1989.capturefixture">
  <application android:hasCode="false" android:label="1989 capture fixture">
    <activity android:name="android.app.Activity" android:exported="true" android:label="Granny: Legacy">
      <intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter>
    </activity>
  </application>
</manifest>
XML
"$t/aapt2" link -I "$ANDROID_HOME/platforms/android-35/android.jar" --manifest "$work/AndroidManifest.xml" --min-sdk-version 28 --target-sdk-version 34 --version-code 1 --version-name 1.0 -o "$work/unsigned.apk"
# This key certifies only the dummy installation. Never sign a fixture with the release key.
keytool -genkeypair -noprompt -keystore "$work/test.p12" -storetype PKCS12 -storepass fixture-only -alias fixture -keyalg RSA -keysize 2048 -validity 2 -dname 'CN=1989 disposable UI fixture'
"$t/apksigner" sign --ks "$work/test.p12" --ks-key-alias fixture --ks-pass pass:fixture-only --out "$work/fixture.apk" "$work/unsigned.apk"
adb install "$work/fixture.apk"
