#!/usr/bin/env bash
# Build the fixed in-game host; the .roto supplies only validated declarative settings.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); out=$1; mkdir -p "$out"; tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
android="$ANDROID_HOME/platforms/android-35/android.jar"; tools="$ANDROID_HOME/build-tools/35.0.0"; mkdir -p "$tmp"/{api,own,dex}
javac --release 8 -d "$tmp/test" "$here/src/app/buffer/n1989/game/ControlLayout.java" "$here/test/ControlLayoutTest.java"
java -ea -cp "$tmp/test" app.buffer.n1989.game.ControlLayoutTest
javac --release 8 -classpath "$android" -d "$tmp/api" "$here/compile-only/com/unity3d/player/UnityPlayerActivity.java"
python3 "$here/../../local-game/portable_keys.py" "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" "$tmp/StockSettingsNames.java"
javac --release 8 -classpath "$android:$tmp/api" -d "$tmp/own" "$here"/src/app/buffer/n1989/game/*.java "$tmp/StockSettingsNames.java"
jar cf "$tmp/compile-only.jar" -C "$tmp/api" .; jar cf "$tmp/stats.jar" -C "$tmp/own" .
"$tools/d8" --min-api 28 --lib "$android" --classpath "$tmp/compile-only.jar" --output "$tmp/dex" "$tmp/stats.jar"
python3 - "$tmp/dex/classes.dex" "$out" "$here/host-max-bytes.txt" <<'PY'
import hashlib,json,sys,struct,zipfile,os
from pathlib import Path
b=Path(sys.argv[1]).read_bytes(); dest=Path(sys.argv[2]);limit=int(Path(sys.argv[3]).read_text())
assert b.startswith(b'dex\n') and 1024 <= len(b) <= limit <= 65536, 'Built-in host does not fit the player packaging budget'
print(f'::notice title=Built-in host size::{len(b)} of {limit} bytes')
with zipfile.ZipFile(Path(os.environ['RUNNER_TEMP'])/'granny-legacy-v1.3.3.apk') as z:
    import re
    dex=[n for n in z.namelist() if re.fullmatch(r'classes(?:[2-9][0-9]*)?\.dex',n)];assert 0<len(dex)<9
    for n in dex:assert b'app/buffer/n1989/game/StatsActivity' not in z.read(n)
    assert 'classes.dex' in dex;extra='classes%d.dex'%(len(dex)+1);assert extra not in z.namelist()
(dest/'frame-meter.bin').write_bytes(b);(dest/'frame-meter.json').write_text(json.dumps(dict(member=extra,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))))
PY
