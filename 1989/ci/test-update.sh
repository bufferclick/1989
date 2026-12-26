#!/usr/bin/env bash
# Prepare two instrumentation assets before assembleDebugAndroidTest.
# Prepare two tiny, non-shipping future-version APKs for archive/signature verification tests.
# Both have the manager's package name. Only one has the installed DEBUG manager's signer.
set -euo pipefail
w=$(mktemp -d "$RUNNER_TEMP/1989-update.XXXXXX"); trap 'rm -rf -- "$w"' EXIT
t="$ANDROID_HOME/build-tools/35.0.0"; version=$(cat 1989/android/version.txt)
year=${version%.*}; seq=$((${version#*.}+1)); (( seq < 1000 )); code=$((10#$year * 1000 + seq))
cat > "$w/AndroidManifest.xml" <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="app.buffer.n1989"><application android:label="Updater test only" android:hasCode="false"/></manifest>
XML
"$t/aapt2" link -I "$ANDROID_HOME/platforms/android-35/android.jar" --manifest "$w/AndroidManifest.xml" --min-sdk-version 28 --target-sdk-version 35 --version-code "$code" --version-name "$year.$seq" -o "$w/base.apk"
keytool -genkeypair -noprompt -keystore "$w/foreign.p12" -storepass testing -alias other -keyalg RSA -keysize 2048 -validity 2 -dname 'CN=Updater test fixture'
"$t/apksigner" sign --ks "${DEBUG_TEST_STORE:?Gradle debug keystore path required}" --ks-pass pass:android --ks-key-alias androiddebugkey --out "$w/same.apk" "$w/base.apk"
"$t/apksigner" sign --ks "$w/foreign.p12" --ks-pass pass:testing --ks-key-alias other --out "$w/foreign.apk" "$w/base.apk"
dest=1989/android/app/build/generated/update-checks
mkdir -p "$dest"
for name in same foreign; do "$t/apksigner" verify "$w/$name.apk"; cp "$w/$name.apk" "$dest/$name.apk"; done
