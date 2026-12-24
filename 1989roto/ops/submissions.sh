#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
usage(){ echo 'Use --check (read-only), --deploy, or --phone-deploy (Google sign-in, then deploy).' >&2; exit 2; }
[[ $# == 1 ]] || usage
echo 'Legacy callable tool for PR #11 and earlier. Current submissions use RTDB, not this deploy. See ops/SUBMISSIONS.md.' >&2
case "$1" in
  --check) exec python3 "$root/ops/submission-status.py" ;;
  --deploy|--phone-deploy) ;;
  *) usage ;;
esac
[[ -t 0 && -t 1 ]] || { echo 'Run this in an interactive terminal so you can review the Firebase prompts.' >&2; exit 2; }
cd "$root"
for tool in node npm python3; do command -v "$tool" >/dev/null || { echo "Missing $tool. See ops/SUBMISSIONS.md for the setup commands." >&2; exit 2; }; done
node -e 'if (process.versions.node.split(".")[0] !== "22") { console.error("Use Node 22. On Android, use the Termux steps in ops/SUBMISSIONS.md."); process.exit(1); }'
cli=(npm exec --yes --package=firebase-tools@14.25.1 -- firebase)
if [[ $1 == --phone-deploy ]]; then
  echo 'Sign in with the Google account you use for modsfor1989. Open the Firebase CLI link on your phone; enter its authorization code only in this terminal.'
  "${cli[@]}" login --no-localhost
  # Source discovery on a phone under PRoot can take longer than the desktop default.
  export FUNCTIONS_DISCOVERY_TIMEOUT="${FUNCTIONS_DISCOVERY_TIMEOUT:-60}"
elif [[ ${CLOUD_SHELL:-} == true ]]; then
  gcloud projects describe modsfor1989 --format='value(projectId)' >/dev/null
fi
npm ci --prefix functions --ignore-scripts --no-audit --no-fund
npm test --prefix functions
# No --force, billing-plan change, auth hooks, RTDB rule edits, role grants or signer access.
printf '%s\n' 'Deploying submitOverlayV2, reviewOverlay and publishRevision to modsfor1989 (Blaze billing required).' \
  'Review the CLI prompts, including retry billing. Cancel if it asks to delete functions or provision an unrelated secret.'
"${cli[@]}" deploy --project modsfor1989 --config firebase.json \
  --only functions:roto:submitOverlayV2,functions:roto:reviewOverlay,functions:roto:publishRevision
python3 ops/submission-status.py --expect-auth-wall || {
  echo 'The deploy command finished, but the endpoint is not confirmed yet. Run --check before attempting another deploy.' >&2
  exit 1
}
printf '%s\n' 'Legacy service verified. This did not change the current site’s database rules.'
