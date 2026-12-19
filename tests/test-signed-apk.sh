#!/usr/bin/env bash
set -euo pipefail
mkdir -p device-ui
script=tests/device-smoke.py
budget=14m
case "$2" in
  bed) script=tests/signed_bed.py; budget=9m ;;
  book|garage) script=tests/signed_book.py; budget=9m ;;
  attic) script=tests/signed_escape.py; budget=27m ;;
  escape) script=tests/signed_escape.py; budget=52m ;;
esac
timeout --kill-after=5s "$budget" "$RUNNER_TEMP/apk-test/bin/python" -u "$script" "$@" 2>&1 | tee device-ui/checks.log || {
  echo "::error title=Signed Android test::$(tail -9 device-ui/checks.log | tr '\n' ' ' | cut -c1-2000)"
  adb logcat -d -s RustStdoutStderr android-activity AndroidRuntime DEBUG >device-ui/renderer.log || true
  echo "::notice title=Renderer diagnostics::$(tail -12 device-ui/renderer.log | tr '\n' ' ' | cut -c1-2000)"
  exit 1
}
