#!/usr/bin/env bash
# Build the fixed in-game host; the .roto supplies only validated declarative settings.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); out=$1; mkdir -p "$out"; tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
android="$ANDROID_HOME/platforms/android-35/android.jar"; tools="$ANDROID_HOME/build-tools/35.0.0"; mkdir -p "$tmp"/{api,own,dex}
# First-party, read-only native producer counter. Match the pinned stock ABIs;
# never add an x86 lib that would change Android's ABI selection for Unity.
ndk=${ANDROID_NDK_HOME:-${ANDROID_NDK_LATEST_HOME:-}}
if [[ ! -d "$ndk/toolchains/llvm" ]]; then ndk=$(find "$ANDROID_HOME/ndk" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1); fi
for entry in 'arm64-v8a:aarch64-linux-android' 'armeabi-v7a:armv7a-linux-androideabi'; do
  abi=${entry%:*}; cc="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/${entry#*:}26-clang"
  "$cc" -std=c11 -Os -Wall -Wextra -Werror -shared -fPIC -Wl,--build-id=none,-z,max-page-size=16384,-s -o "$out/frames-$abi.bin" "$here/ndk/game_frames.c" -lEGL
  test "$(wc -c < "$out/frames-$abi.bin")" -le 32768
done
javac --release 8 -classpath "$android" -d "$tmp/api" "$here/compile-only/com/unity3d/player/UnityPlayerActivity.java"
python3 "$here/../../local-game/portable_keys.py" "$RUNNER_TEMP/granny-legacy-v1.3.3.apk" "$tmp/StockSettingsNames.java"
javac --release 8 -classpath "$android:$tmp/api" -d "$tmp/own" "$here"/src/app/buffer/n1989/game/*.java "$here"/shared/app/buffer/n1989/game/*.java "$tmp/StockSettingsNames.java"
# Compile regressions separately: no test class goes in stats.jar or the game.
mkdir "$tmp/tests"
javac --release 8 -classpath "$android:$tmp/own" -d "$tmp/tests" "$here/test/RendererChoiceTest.java" "$here/test/AuditionMuteTest.java" "$here/test/TitleOutputTest.java" "$here/test/TouchRouteTest.java" "$here/test/NativeTitleTest.java" "$here/test/IntroMultiplierTest.java" "$here/test/ProducerWindowTest.java" "$here/test/FrameRouteHealthTest.java"
java -cp "$tmp/tests:$tmp/own:$android" app.buffer.n1989.game.RendererChoiceTest
java -cp "$tmp/tests:$tmp/own" app.buffer.n1989.game.AuditionMuteTest
java -cp "$tmp/tests:$tmp/own" app.buffer.n1989.game.TouchRouteTest
java -cp "$tmp/tests:$tmp/own" app.buffer.n1989.game.TitleOutputTest
java -cp "$tmp/tests:$tmp/own" app.buffer.n1989.game.NativeTitleTest
java -cp "$tmp/tests:$tmp/own" app.buffer.n1989.game.IntroMultiplierTest
java -cp "$tmp/tests:$tmp/own" app.buffer.n1989.game.ProducerWindowTest
java -cp "$tmp/tests:$tmp/own" app.buffer.n1989.game.FrameRouteHealthTest
jar cf "$tmp/compile-only.jar" -C "$tmp/api" .; jar cf "$tmp/stats.jar" -C "$tmp/own" .
# Keep both Android entry points and their Unity/Android callbacks by name. Shrink
# only the app-owned adapter, never a class from the game or the compile-only jar.
cat > "$tmp/host.pro" <<'EOF'
# Minify only our private implementation. Short names live under our own
# package, not in e.g. a.a where the original app may already define classes.
-repackageclasses app.buffer.n1989.game.internal
-keep class app.buffer.n1989.game.GameFrames { private static native long next(long,long); }
-keep,allowoptimization class app.buffer.n1989.game.StatsActivity { public *; protected *; }
-keep,allowoptimization class app.buffer.n1989.game.SettingsFileActivity { public *; protected *; }
EOF
java -cp "$tools/lib/d8.jar" com.android.tools.r8.R8 --release --min-api 26 --lib "$android" --lib "$tmp/compile-only.jar" --pg-conf "$tmp/host.pro" --output "$tmp/dex" "$tmp/stats.jar"
python3 - "$tmp/dex/classes.dex" "$out" "$here/host-max-bytes.txt" <<'PY'
import hashlib,json,sys,struct,zipfile,os
from pathlib import Path
b=Path(sys.argv[1]).read_bytes(); dest=Path(sys.argv[2]);limit=int(Path(sys.argv[3]).read_text())
assert b.startswith(b'dex\n') and 1024 <= len(b) <= limit <= 122880, f'Built-in host {len(b)} bytes, budget {limit}'
# Verify defined classes (not referenced framework classes) in the emitted DEX.
def defined_classes(data):
    ns,strings,nt,types=struct.unpack_from('<IIII',data,56);nc,defs=struct.unpack_from('<II',data,96)
    name=lambda off:struct.unpack_from('<I',data,off)[0];classes=set()
    for row in range(nc):
        type_id=name(defs+32*row);assert type_id<nt
        string_id=name(types+4*type_id);assert string_id<ns
        i=name(strings+4*string_id)
        while data[i]&128:i+=1
        classes.add(data[i+1:data.index(b'\0',i+1)])
    assert len(classes)==nc
    return classes
classes=defined_classes(b)
# R8 supplies this specific API-model interface stub on older Android. It is
# already present in the issued 26.20 host; framework classes win on 29+.
foreign={n for n in classes if not n.startswith(b'Lapp/buffer/n1989/game/')}
assert foreign<={b'Landroid/os/PowerManager$OnThermalStatusChangedListener;'}, sorted(foreign)
assert {b'Lapp/buffer/n1989/game/StatsActivity;',b'Lapp/buffer/n1989/game/SettingsFileActivity;'}<=classes
print(f'::notice title=Built-in host size::{len(b)} of {limit} bytes')
with zipfile.ZipFile(Path(os.environ['RUNNER_TEMP'])/'granny-legacy-v1.3.3.apk') as z:
    import re
    dex=[n for n in z.namelist() if re.fullmatch(r'classes(?:[2-9][0-9]*)?\.dex',n)];assert 0<len(dex)<9
    for n in dex:
        overlap=defined_classes(z.read(n)) & classes;assert not overlap, ('Host class collision', n, sorted(overlap))
    assert 'classes.dex' in dex;extra='classes%d.dex'%(len(dex)+1);assert extra not in z.namelist()
(dest/'frame-meter.bin').write_bytes(b);(dest/'frame-meter.json').write_text(json.dumps(dict(member=extra,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))))
PY
