#!/usr/bin/env bash
# Compile application code, not a Java wrapper. CI and local builds use the same path.
set -euo pipefail
cd "$(dirname "$0")/.."
ndk=${ANDROID_NDK_HOME:-${ANDROID_HOME:?Set ANDROID_HOME}/ndk/28.2.13676358}
case "$(uname -s)" in Linux) host=linux-x86_64;; Darwin) host=darwin-x86_64;; *) echo 'Use a Linux or macOS build host.' >&2; exit 1;; esac
bin="$ndk/toolchains/llvm/prebuilt/$host/bin"
for abi in ${ANDROID_ABIS:-arm64-v8a armeabi-v7a x86_64}; do
  case "$abi" in arm64-v8a) target=aarch64-linux-android;clang=$target;; armeabi-v7a) target=armv7-linux-androideabi;clang=armv7a-linux-androideabi;; x86_64) target=x86_64-linux-android;clang=$target;; *) exit 2;; esac
  key=${target//-/_}; export "CARGO_TARGET_${key^^}_LINKER=$bin/${clang}24-clang" "CC_$key=$bin/${clang}24-clang" "AR_$key=$bin/llvm-ar"
  export "CARGO_TARGET_${key^^}_RUSTFLAGS=-C link-arg=-Wl,-z,max-page-size=16384"
  cargo build --locked --release --manifest-path native/Cargo.toml --target "$target"
  out="app/build/rustJniLibs/$abi/librustlegacy.so"; mkdir -p "$(dirname "$out")"
  "$bin/llvm-strip" --strip-unneeded -o "$out" "native/target/$target/release/librustlegacy.so"
  for symbol in ANativeActivity_onCreate android_main; do "$bin/llvm-nm" --defined-only --dynamic "$out" | grep -w "$symbol"; done
done
