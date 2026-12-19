#!/usr/bin/env bash
set -euo pipefail
mkdir -p device-ui
"$RUNNER_TEMP/apk-test/bin/python" -u tests/device-smoke.py "$@" 2>&1 | tee device-ui/checks.log || {
  echo "::error title=Signed Android test::$(tail -9 device-ui/checks.log | tr '\n' ' ' | cut -c1-2000)"
  adb logcat -d -s RustStdoutStderr android-activity AndroidRuntime DEBUG >device-ui/renderer.log || true
  echo "::notice title=Renderer diagnostics::$(tail -12 device-ui/renderer.log | tr '\n' ' ' | cut -c1-2000)"
  exit 1
}
