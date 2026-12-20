#!/usr/bin/env bash
# Export original scenes and assets, not an Android build. Use a fresh output directory.
set -euo pipefail
if [[ $# != 3 ]]; then echo 'Usage: export.sh AssetRipper.GUI.Free extracted-PC-folder NEW-output-dir' >&2; exit 2; fi
bin=$(realpath "$1"); src=$(realpath "$2"); dest=$(realpath -m "$3")
# The headless upstream tool deletes nonempty destinations; never let it do that.
[[ -x "$bin" && -f "$src/GameAssembly.dll" && -f "$src/Granny Legacy_Data/level1" && ! -e "$dest" ]] || exit 2
mkdir "$dest"
log="$dest/export.log"; port=${ASSETRIPPER_PORT:-16731}; url="http://127.0.0.1:$port"
# Select an unused port; don't send filesystem paths to an already-running server.
python3 -c 'import socket,sys; s=socket.socket(); s.bind(("127.0.0.1",int(sys.argv[1]))); s.close()' "$port"
"$bin" --headless --port "$port" >"$log" 2>&1 & pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
curl --noproxy '*' -fsS --retry 10 --retry-all-errors --retry-max-time 45 --retry-delay 1 "$url/" -o /dev/null
post_path() {
  local code
  code=$(curl --noproxy '*' -sS --max-time 2100 -o /dev/null -w '%{http_code}' --data-urlencode "Path=$2" "$url/$1")
  [[ "$code" == 302 ]] || { echo "AssetRipper $1 returned HTTP $code" >&2; return 1; }
}
post_path LoadFolder "$src"
post_path Export/UnityProject "$dest/reconstruction"
project="$dest/reconstruction/ExportedProject"
test -s "$project/ProjectSettings/ProjectVersion.txt" && test -d "$project/Assets"
python3 "$(dirname "${BASH_SOURCE[0]}")/export_report.py" "$src" "$project" "$dest/export-report.json"
