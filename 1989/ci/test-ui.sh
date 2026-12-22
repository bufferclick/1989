#!/usr/bin/env bash
set -euo pipefail
adb install -r 1989/android/app/build/outputs/apk/debug/app-debug.apk
adb install -r -t 1989/android/app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
adb install -r 1989/android/proof-host/build/outputs/apk/debug/proof-host-debug.apk
bash 1989/ci/test-update.sh
adb shell wm size 1080x2400
adb shell wm density 420
result=$(adb shell am instrument -w app.buffer.n1989.test/androidx.test.runner.AndroidJUnitRunner | tr -d '\r')
printf '%s\n' "$result"
if ! grep -Eq '^OK \(6 tests\)' <<<"$result"; then
  echo "::error title=1989 Android interaction tests::$(grep -E '^Error in |^Caused by:|^FAILURES|^INSTRUMENTATION_FAILED|AssertionFailedError:|AssertionError:' <<<"$result" | head -10 | tr '\n' ' ' | cut -c1-2600)"
  exit 1
fi


python3 1989/ci/preview.py
