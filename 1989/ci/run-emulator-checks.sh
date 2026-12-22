#!/usr/bin/env bash
# Keep a useful annotation even when an adb install or shell command fails before JUnit starts.
set -eu
log="$RUNNER_TEMP/1989-emulator-checks.log"
if bash -x 1989/ci/test-ui.sh > "$log" 2>&1; then tail -50 "$log"; else
  tail -100 "$log"
  python3 - "$log" <<'PY'
from pathlib import Path
import sys
s=' '.join(Path(sys.argv[1]).read_text(errors='replace').splitlines()[-18:])[-3300:]
print('::error title=Emulator check output::'+s.replace('%','%25'))
PY
  exit 1
fi
