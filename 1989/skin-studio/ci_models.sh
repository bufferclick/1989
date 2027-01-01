#!/usr/bin/env bash
set -euo pipefail
# External inputs to the disposable visual trial only. No GLBs in the player,
# pack, or artifact. Credits and original model links in skin-studio/jojo.md.
gh api repos/olyassrr-hue/Slat/git/blobs/a198f134db8303e9a932ca26421d500866698ac3 --jq .content | base64 -d > "$RUNNER_TEMP/dio.glb"
gh api repos/olyassrr-hue/Slat/git/blobs/ef400015f6418ec6e0f33665f9c1bd3f86235eae --jq .content | base64 -d > "$RUNNER_TEMP/hierophant.glb"
echo "073fda345520596999b188d8d0d9694d5c3f6ebca329a00eb9a3c22ccdddfb34  $RUNNER_TEMP/dio.glb" | sha256sum -c -
echo "f53f804597529ae480d1e11a3c67114cf010efe0863ebeab0b6ba0f18df0078e  $RUNNER_TEMP/hierophant.glb" | sha256sum -c -
