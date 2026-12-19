# Granny: Legacy — Buffer's Mobile Rust Port

Android 7.0+ landscape **menu** port of the [PC v1.0.3 release](https://github.com/bufferclick/captest/releases/tag/v1.0.3). Install `RustLegacy<version>.apk` from [Releases](https://github.com/bufferclick/captest/releases). The mobile release tag is separate from the PC game.

### What runs on the phone

All application code is Rust (`native/src`), loaded directly by Android's built-in `android.app.NativeActivity`. No application Java/Kotlin, DEX, JavaScript, HTML, WebView, Unity player, gameplay levels or video player. Rust uses the installed Android display, audio, HTTPS and browser APIs. Gradle, shell and Python are packaging, tests and **offline** asset tools, not app runtime code.

* The first scene drawn is the interactive title. No in-game loading screen, network bootstrap or artificial delay. Android controls its own system launch transition. Theme cutout support and sticky immersive mode fill the entire physical surface; controls and touch regions share one safe-area transform. Bottom controls sit above the launcher’s gesture area without shrinking the hall or title. Extra space moves the title's left/right groups apart instead of stretching the lettering.
* The hallway uses the PC plate and cropped original poses, not a new character design or a real-time Unity simulation. Offline motion compensation removes duplicate samples in the software reference capture. Rust traverses the pose atlas with eased endpoints and sub-frame blending on Android's **display callbacks**, not a 12 fps recording. The title artwork is ready for direct texture upload. Batched glyphs/sprites stay on the GPU until a control or layout changes; compatible swapchains only repaint the moving region. Static panels wait for input. Audio decoders never block the first frame.
* Play → Options → both Visuals pages → Game Tips → final Continue: **Coming soon**. All PC difficulty/item/seed/graphics choices, unlock conditions, store pages, capsule odds, skin inventory, achievement lists and translations come from the menu assets. Advanced graphics changes are a draft until Apply & Save. PC graphics API, resolution, FPS cap and window mode are saved gameplay preferences; they do not change Android's driver or take the phone out of fullscreen.
* The public Speedrun.com leaderboard supports categories, subcategory filters, ten runs per page, dates, times and external video links. Game Jolt opens in the browser, not a credential form. Purchases, settings and skins persist in an app-private JSON file; no invented coins, achievements or remote account sync. This release does not import the older WebView's browser-storage profile.

### Published 1.2.0

[Download the signed APK](https://github.com/bufferclick/captest/releases/download/mobile-1.2.0/RustLegacy1.2.0.apk) · [Release notes](https://github.com/bufferclick/captest/releases/tag/mobile-1.2.0) · [Build and Android checks](https://github.com/bufferclick/captest/actions/runs/50514213029). This release uses a preview signer; an existing 1.1.0 install must be uninstalled, which removes its local data.

Both API 34 emulator layouts (960×540 and 1068×480 with a 48 px left cutout) passed the menu, language round trip, saved-language restart and Home/resume checks with single digitizer contacts. The median time from a process-cold launch to **both Play and the title being visible** was 7.01 s, versus 17.29 s for 1.1.0 (three launches per build on the same emulator). The first 120 title swap intervals averaged 18.4/s and 22.6/s on the respective software-rendered emulators. A 60 Hz animation timeline is **not** a measured 60 FPS result on a physical phone.

### Reproduce a release build

Use a Linux build host with JDK 17, Gradle 8.9, Android SDK 34, Build Tools 35.0.0, NDK 28.2.13676358, and Rust 1.95.0. The emulator test also runs on Linux.

```sh
export RUSTUP_TOOLCHAIN=1.95.0
rustup target add aarch64-linux-android armv7-linux-androideabi x86_64-linux-android
cargo test --locked --manifest-path native/Cargo.toml
tools/build-native.sh
gradle :app:assembleRelease
```

The APK must contain `lib/{arm64-v8a,armeabi-v7a,x86_64}/librustlegacy.so` and no DEX or web runtime. Build & Release APK in Actions runs the model/geometry tests, cross-compiles, aligns (16 KB pages), signs and verifies the release, then actually installs that **signed file** on an API 34 x86_64 emulator. The device job exercises title motion, fullscreen at two landscape ratios including a simulated cutout, real taps, Android Back, lifecycle and the gameplay guard. Each emulator uses its own physical panel size and the emulated hardware touchscreen. Screenshots and first-swap/title timing are in `device-16x9` and `device-wide-cutout`. For an optional three-launch comparison to an older release, dispatch with `baseline` set to its version (e.g. `1.1.0`). Emulator timing isn't a guarantee about a particular handset.

Bump `mobileVersion`, `mobileVersionCode` and the crate version/lock for an update. Dispatch `build-apk.yml` on the working branch. Only a passing build and device test can create `mobile-<version>` with `RustLegacy<version>.apk`; reruns cannot replace published binaries. Configure `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD` in Actions for a stable signer. Without these the APK uses a **one-run preview key**: installing a build with a different signer requires uninstalling the previous app, deleting its local data.

### Asset provenance

`native/data/scene.json` is the exported PC `level0` Canvas layout; `art/pc` is source artwork/typefaces. `tools/import_pc.py` verifies and reads the repository's pinned PC archive. `tools/pack_atlases.py NotoSerifSC-Regular.otf` builds GPU sprite and glyph sheets; Chinese glyphs use Noto Serif SC (OFL notice in `docs/licenses`). To reproduce the title motion, run `tools/capture_idle.py ARCHIVE OUTPUT` on a disposable interactive Windows desktop, then `tools/bake_idle.py OUTPUT app/src/main/assets/native/idle` (Pillow, NumPy, OpenCV and etcpak). The normal build uses **only checked-in assets** and the Rust dependency lock; it doesn't launch the PC game or download fonts/art. `docs/pc-reference` contains original menu screenshots for comparison.
