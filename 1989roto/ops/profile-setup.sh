#!/usr/bin/env bash
# For the project's Google Cloud operator only. No secrets to copy to GitHub.
set -euo pipefail
if [[ $# != 1 || ( "$1" != --check && "$1" != --install-if-empty && "$1" != --upgrade-profile-rules && "$1" != --upgrade-site-rules && "$1" != --upgrade-authored-pack-likes && "$1" != --update-curated-likes ) ]]; then
  echo 'Use --check (read only), --upgrade-site-rules (recognized 1989 community policy), --update-curated-likes (current eight first-party targets), or --install-if-empty (initial setup).' >&2
  exit 2
fi
functions=$(cd -- "$(dirname -- "$0")/../functions" && pwd)
echo 'Realtime Database: modsfor1989-default-rtdb | Project: modsfor1989 | Region: europe-west1'
if [[ ${CLOUD_SHELL:-} == true ]]; then
  gcloud projects describe modsfor1989 --format='value(projectId)' >/dev/null
fi
npm ci --prefix "$functions" --ignore-scripts --no-audit --no-fund --loglevel=error
GOOGLE_CLOUD_PROJECT=modsfor1989 GOOGLE_CLOUD_QUOTA_PROJECT=modsfor1989 exec node "$functions/profile-setup.js" "$1"
