#!/usr/bin/env bash
set -euo pipefail
track=stable
unsigned_only=false
if (( $# )); then
  [[ $# == 1 ]] || { echo 'Choose one player build mode' >&2; exit 2; }
  case "$1" in
    --unsigned-only) unsigned_only=true ;; # Normal player, without CI upgrade fixtures or keys.
    --device-test-only) track=fixture ;;
    *) echo 'Unknown player build mode' >&2; exit 2 ;;
  esac
fi
s=1989/mod-studio; d="$RUNNER_TEMP/studio"; t="$ANDROID_HOME/build-tools/35.0.0"; mkdir -p "$d/out"
python 1989/wake-lab/recipe.py "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" 1989/title-build/app/src/main/assets/profile.json "$t" "$d/wake.json"
cmp "$d/wake.json" "$s/app/src/main/recipes/wake.json"
world=1989/android/app/build/generated/player-world; mkdir -p "$world"
bash 1989/performance-lab/android/build.sh "$world"
python -m pip install -q -r 1989/mod-studio/requirements-build.txt
python 1989/game-settings/preview_recipe.py "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" "$world/song-previews.json"
python 1989/game-settings/menu_lettering.py "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" "$world/menu-lettering.json"
face_args=(); if [[ "$track" == fixture ]]; then face_args+=("$RUNNER_TEMP/control-references"); fi
python 1989/game-settings/control_faces.py "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" "$world/control-faces.json" "${face_args[@]}"
python 1989/world-settings/fields.py "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" "$world/world.json"
skin_args=()
if [[ -n "${SKIN_DEVICE:-}" ]]; then
  [[ "$track" == fixture && "$SKIN_DEVICE" == non-shipping-observer ]] || { echo 'Refusing a test camera in an ordinary game'; exit 1; }; skin_args=(--test-camera)
fi
python 1989/skin-studio/skin_recipe.py "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" "$world/world.json" "$world/textures.json" "${skin_args[@]}" 2>"$d/skin-layout.err" || {
  tail -12 "$d/skin-layout.err" >&2
  echo "::error title=Player visual layout::$(tail -5 "$d/skin-layout.err" | tr '\n' ' ' | cut -c1-1800)"
  exit 1
}
python 1989/intro-lab/player_recipe.py "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" "$world/world.json" "$world/intro.json"
python 1989/spawn-build/player_recipe.py "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" "$world/world.json" "$world/intro.json" "$world/room-layouts.json" --hud "$world/controls.json" --visuals "$world"
python 1989roto/tools/compiler.py 1989roto/mods-src/fast-intro "$d/out/Fast-Intro.roto"; cmp "$d/out/Fast-Intro.roto" 1989/mods/Fast-Intro.roto
python 1989roto/tools/compiler.py 1989roto/mods-src/low-gravity "$d/out/Low-gravity.roto"
python 1989roto/tools/compiler.py 1989roto/mods-src/performance-stats "$d/out/Performance-Stats.roto"; cmp "$d/out/Performance-Stats.roto" 1989/mods/Performance-Stats.roto
for pair in 'double-saturation Double-Saturation' 'custom-music Custom-Music' 'unlock-all Unlock-All' 'better-controls Better-Controls' 'dynamic-joystick Dynamic-Joystick' 'no-annoying-controls No-Annoying-Controls' 'textures TEXTURES'; do
  read -r slug name <<<"$pair"; python 1989roto/tools/compiler.py "1989roto/mods-src/$slug" "$d/out/$name.roto"; cmp "$d/out/$name.roto" "1989/mods/$name.roto"
done
python 1989/spawn-build/build_pack.py 1989roto/Granny-Spawn-Selector.1989project "$d/Granny-Spawn-Selector.roto"
cmp "$d/Granny-Spawn-Selector.roto" 1989/mods/Granny-Spawn-Selector.roto
cp 1989/mods/Legacy-Granny.roto "$d/out/"
# Consume the actual standalone Windows EXE's smoke project, not a locally reconstructed facsimile.
# Windows run 51371309805, item From-EXE.roto in artifact 17678078648.
echo '8a52205197d61265668a2b07bdca213ca6806df4fd381a5e43820ff9c8ba5ac8  1989/mod-studio/ci/fixtures/Morning.roto' | sha256sum --check -
cp "$s/ci/fixtures/Morning.roto" "$d/Morning.roto"
version=$(cat "$s/version.txt")
build() {
  if ! gradle -p 1989/android :app:assembleModstudio "$@" --console plain > "$d/compile" 2>&1; then
    tail -90 "$d/compile"; echo "::error title=Player build::$(grep -iE '(^e:|error:|^\* What went wrong:|Execution failed|^> A failure occurred)' "$d/compile" | tail -15 | tr '\n' ' ')"; return 1
  fi
}
unsigned=1989/android/app/build/outputs/apk/modstudio/app-modstudio-unsigned.apk
build -PplayerTrack="$track"; cp "$unsigned" "$d/player-unsigned.apk"
if [[ "$track" == fixture || "$unsigned_only" == true ]]; then exit 0; fi
# Exercise the real updater with TWO isolated, non-shipping versions. The retained signer never signs fixtures.
umask 077; key="$d/fixture-signing.p12"; trap 'rm -f -- "$key"' EXIT
export TEST_PASS="$(openssl rand -hex 24)"; keytool -genkeypair -noprompt -keystore "$key" -storepass:env TEST_PASS -storetype PKCS12 -alias fixture -keyalg RSA -keysize 2048 -validity 30 -dname 'CN=Non-shipping update fixture'
for v in 26.13 "$version"; do
  opts=(-PplayerTrack=fixture); [[ "$v" == "$version" ]] || opts+=(-PplayerFixtureEdition="$v")
  build "${opts[@]}"; "$t/apksigner" sign --ks "$key" --ks-pass env:TEST_PASS --out "$d/fixture-$v.apk" "$unsigned"; "$t/apksigner" verify "$d/fixture-$v.apk"
  "$t/aapt" dump badging "$d/fixture-$v.apk" > "$d/fixture.txt"; grep -F "package: name='app.buffer.n1989.player.rehearsal'" "$d/fixture.txt" | grep -F "versionName='$v'"
done
