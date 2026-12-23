#!/usr/bin/env bash
set -euo pipefail
case "$(jq -er '.experiment' 1989/stock-lab/experiment.json)" in
  interaction) entry=interaction.py;;
  layout) entry=layout_experiment.py;;
  title) entry=title_nodes.py;;
  *) echo 'Unknown stock experiment' >&2; exit 1;;
esac
"$RUNNER_TEMP/lab/bin/python" "1989/stock-lab/$entry" "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" "$RUNNER_TEMP/stock-lab-output"
