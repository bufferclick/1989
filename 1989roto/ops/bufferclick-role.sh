#!/usr/bin/env bash
# Run in the trusted operator's Cloud Shell. Never embed this script or admin credentials in the site.
set -euo pipefail
case "${1:-}" in
  --grant|--check) [[ $# == 1 ]] || { echo 'Expected one action: --check or --grant.' >&2; exit 2; } ;;
  *) echo 'Use --check to inspect the role or --grant to give @bufferclick the 1989 moderation role.' >&2; exit 2 ;;
esac
functions=$(cd -- "$(dirname -- "$0")/../functions" && pwd)
echo 'Project: modsfor1989 | Site role: moderator | GitHub: bufferclick (ID 266074872)'
if [[ ${CLOUD_SHELL:-} == true ]]; then
  # Trigger Google's own Cloud Shell authorization prompt without printing or passing a token.
  gcloud projects describe modsfor1989 --format='value(projectId)' >/dev/null
fi
npm ci --prefix "$functions" --ignore-scripts --no-audit --no-fund --loglevel=error
GOOGLE_CLOUD_PROJECT=modsfor1989 GOOGLE_CLOUD_QUOTA_PROJECT=modsfor1989 exec node "$functions/grant-buffer.js" "$1"
