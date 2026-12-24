#!/usr/bin/env bash
# Build a disposable compatibility host, not a release or an installer for users.
set -euo pipefail
[[ $RUNNER_ENVIRONMENT == github-hosted && -z ${PLAYER_SIGNING:-} ]]
d="$RUNNER_TEMP/studio"; mkdir -p "$d/out"; apk="$RUNNER_TEMP/granny-legacy-v1.3.3.apk"
g=1989/android/app/build/generated; world="$g/player-world"; rooms="$g/test-room-selector"; mkdir -p "$world" "$rooms"
bash 1989/performance-lab/android/build.sh "$world"
python 1989/world-settings/fields.py "$apk" "$world/world.json"
python 1989/intro-lab/player_recipe.py "$apk" "$world/world.json" "$world/intro.json"
python 1989/spawn-build/player_recipe.py "$apk" "$world/world.json" "$world/intro.json" "$rooms/room-layouts.json"
# The input mod never enters either assets directory, the APK, or the host's library.
python 1989/spawn-build/test_pack.py
python 1989/spawn-build/build_pack.py 1989roto/Granny-Spawn-Selector.1989project "$RUNNER_TEMP/Granny-Spawn-Selector.roto"
cmp "$RUNNER_TEMP/Granny-Spawn-Selector.roto" 1989/mods/Granny-Spawn-Selector.roto
if ! gradle -p 1989/android :app:assembleModstudio -PplayerTrack=preview -ProomSelectorTrial=true --console plain >"$d/compile.log" 2>&1; then
  echo "::error title=Room test host::$(grep -E '(^e:|error:|^\* What went wrong:|Execution failed)' "$d/compile.log" |tail -12|tr '\n' ' ' |cut -c1-2000)"; exit 1
fi
umask 077; key="$d/temporary-host.p12"; trap 'rm -f -- "$key"' EXIT; export TEMP_PASS="$(openssl rand -hex 22)"
keytool -genkeypair -noprompt -keystore "$key" -storepass:env TEMP_PASS -storetype PKCS12 -alias lab -keyalg RSA -keysize 2048 -validity 7 -dname 'CN=Disposable room test host'
t="$ANDROID_HOME/build-tools/35.0.0"; host="$d/out/1989.apk"; "$t/apksigner" sign --ks "$key" --ks-pass env:TEMP_PASS --out "$host" 1989/android/app/build/outputs/apk/modstudio/app-modstudio-unsigned.apk
"$t/apksigner" verify "$host"; pkg=app.buffer.n1989.player.previewroomtrial; "$t/aapt" dump badging "$host" > "$d/badging"; grep -F "package: name='$pkg'" "$d/badging"; printf '%s\n' "$pkg" > "$d/manager-package"
