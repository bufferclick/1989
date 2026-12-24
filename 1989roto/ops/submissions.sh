#!/usr/bin/env bash
# For the Firebase project operator. A Pages update doesn't install Cloud Functions.
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
case "${1:-}" in
  --check) [[ $# == 1 ]] || exit 2; exec python3 "$root/ops/submission-status.py" ;;
  --deploy) [[ $# == 1 ]] || exit 2 ;;
  *) echo 'Use --check (read-only) or --deploy (install the three review functions in modsfor1989).' >&2; exit 2 ;;
esac
[[ -t 0 && -t 1 ]] || { echo 'Use an interactive terminal in your own Firebase project so you can review deployment prompts.' >&2; exit 2; }
cd "$root"
# Hosted backend requires billing and operator permissions; don't change the plan or grant roles here.
node -e 'if (process.versions.node.split(".")[0] !== "22") { console.error("Select Node 22 (Cloud Shell: nvm install 22 && nvm use 22)."); process.exit(1); }'
if [[ ${CLOUD_SHELL:-} == true ]]; then
  gcloud projects describe modsfor1989 --format='value(projectId)' >/dev/null
fi
npm ci --prefix functions --ignore-scripts --no-audit --no-fund
npm test --prefix functions
# Fixed codebase + function selectors. Do not deploy Auth blocking hooks, change rules,
# delete unrelated functions, change Secrets, or generate credentials on the user's behalf.
printf '%s\n' 'Review the CLI prompts, including retry billing. Cancel if it asks to delete functions or provision an unrelated secret.'
printf '%s\n' 'Deploying submitOverlayV2, reviewOverlay and publishRevision to modsfor1989.'
npm exec --yes --package=firebase-tools@14.25.1 -- firebase deploy --project modsfor1989 --config firebase.json \
  --only functions:roto:submitOverlayV2,functions:roto:reviewOverlay,functions:roto:publishRevision
python3 ops/submission-status.py --expect-auth-wall || {
  echo 'The CLI finished, but reachability is not confirmed. Check the regional function in Firebase Console, then run --check; do not resubmit your mod yet.' >&2
  exit 1
}
printf '%s\n' 'Now visit https://1989.ro.to/submit/ in your own signed-in browser. A submission is confirmed only by its private revision in My submissions.'
