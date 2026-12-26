#!/usr/bin/env bash
# Two full managers, CI-debug signed, separate test-only package ID. Neither is distributed.
set -euo pipefail
out="$RUNNER_TEMP/manager-rehearsal"; mkdir -p "$out"; v=$(cat 1989/android/version.txt)
year=${v%.*}; seq=${v#*.}; if (( seq > 1 )); then old="$year.$((seq-1))"; else old="$((10#$year-1)).999"; fi
for edition in "$old" "$v"; do
  gradle -p 1989/android -PrehearsalEdition="$edition" :app:assembleRehearsal --no-daemon --console plain
  name="1989.$edition.apk"; cp 1989/android/app/build/outputs/apk/rehearsal/app-rehearsal.apk "$out/$name"
  t="$ANDROID_HOME/build-tools/35.0.0"; "$t/apksigner" verify --print-certs "$out/$name" > "$out/$edition.cert"
  "$t/aapt" dump badging "$out/$name" > "$out/$edition.badging"; grep -F "name='app.buffer.n1989.updatecheck'" "$out/$edition.badging" | grep -F "versionName='$edition'"
done
cmp "$out/$old.cert" "$out/$v.cert"; printf '%s\n' "$old" > "$out/old-edition"
