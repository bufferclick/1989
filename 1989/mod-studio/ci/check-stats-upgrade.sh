#!/usr/bin/env bash
# Reuse the production-signed build; never sign another player or issue a tag.
# Isolate device files from the plain retention trial and the main build's output.
set -euo pipefail
[[ "$RUNNER_ENVIRONMENT" == github-hosted && $(cat 1989/mod-studio/version.txt) =~ ^26\.(22|23)$ ]]
base=$RUNNER_TEMP; fresh=$base/populated-stats
mkdir "$fresh"; mkdir "$fresh/previous-stable"
ln "$base/granny-legacy-v1.3.3.apk" "$fresh/granny-legacy-v1.3.3.apk"
prior=$(cat 1989/mod-studio/publish/previous-stable.txt)
ln "$base/issued-$prior/1989.apk" "$fresh/previous-stable/1989.apk"
ln "$base/studio/out/1989.apk" "$fresh/reviewed-player.apk"
RUNNER_TEMP="$fresh" python3 1989/mod-studio/publish/upgrade_game.py --build-check
