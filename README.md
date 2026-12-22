# 1989

**By Buffer · V26.5 preview · Android 9 or later**

A native Android library for `.roto` overlays. Pair an installed copy of Granny: Legacy, arrange the files, launch the game, and see what the installation actually acknowledged. The manager does not bundle or replace the game.

[Download 1989.26.5.apk](https://github.com/bufferclick/1989/releases/download/v26.5/1989.26.5.apk) · [Watch the Android recording](https://github.com/bufferclick/1989/releases/download/v26.5/1989-motion.mp4) · [Download Legacy-Granny.roto](1989/mods/Legacy-Granny.roto?raw=1) · [Release notes](https://github.com/bufferclick/1989/releases/tag/v26.5)

<a href="https://github.com/bufferclick/1989/releases/download/v26.5/1989-motion.mp4"><img src="1989/art/library.png" width="228" alt="The 1989 Library on Android. Open the actual screen recording."></a>

## Use the manager

1. **Install.** Download [Granny: Legacy Mobile from OmGi](https://gamejolt.com/games/grannylegacy/1011593) separately. If you have a V26.1–26.4 manager, keep the original `.roto` files, uninstall **1989 only**, then install this preview and re-import. Android rejects a differently signed in-place upgrade. Do not uninstall the game.
2. **Pair or change the game.** Open **Setup**. Confirm a detected installation, or use **Identify from APK**. After pairing, **Change game APK** is always available. The selected archive must match the package and signer of an installed, launchable copy. A matching title or signature between two local files does not establish official provenance.
3. **Import and arrange.** Tap **import .roto(s)** in Library to open Android Files. Pick up to 16 files and keep up to 32 in the library. **Edit** moves, disables or removes a row. The first enabled file at a path wins. Standard needs no service; the optional Shizuku mode stages only the selected documents. Neither writes to the game’s private directory.
4. **Launch and check.** Use **Launch with mods** and return to the manager. A launch request, a resource being opened, and an acknowledgment from the paired game are three different states. No acknowledgment is shown as a success unless the host actually sends one. The interface uses a flat graphite toolbar, sliding Material tabs, paper lists and a restrained green accent; motion respects Android’s settings.
5. **Export a report.** **Setup → Inspect an APK** works even without pairing or installing it. **Inspect paired installation** also checks installed splits. Choose **Save .txt** for package/version, signer, SDKs, launch availability, opt-in metadata, observed ABIs/engine layout and applicable local launch evidence. No code, game saves, passwords or device IDs are exported.

## The subtitle test

**Stock result: `Legacy-Granny.roto` imported, but did not add a subtitle to Granny: Legacy Mobile 1.3.3.** We paired the user-supplied release APK in signed 1989 v26.5 and launched it on Android 14 with the mod off, on and off again. Every main menu showed the original **GRANNY** / *legacy*. The game does not declare 1989’s ROTO interface. [Watch the 23-second comparison](1989/checks/results/mobile-1.3.3/comparison.mp4?raw=1) · [Report, full captures and package identity](1989/checks/README.md).

[The mod](1989/mods/Legacy-Granny.roto) supplies the text at `overlay/menu/subtitle.txt`. A separate [labelled test host](https://github.com/bufferclick/1989/releases/download/v26.5/1989-test-host.png) renders and acknowledges it. That confirms the file and the opt-in integration, not stock-game compatibility. Neither APK was modified for the stock comparison.

For a cooperating Android host: declare integer `app.buffer.n1989.ROTO_API=1` in the application manifest. Query `content://app.buffer.n1989.overlays/v1/stack` for the enabled `id`, `version`, `title` in priority order. Open `content://app.buffer.n1989.overlays/v1/files/overlay/…` read-only. For a launch receipt, take the `app.buffer.n1989.LAUNCH_ID` intent extra, pass it as `?launch=…` on the file URI, then call `ContentResolver.call` on the provider with method `applied`, launch ID as `arg`, and `path` in the extras **after** applying that resource. Only an open for the same launch, winning mod and stack is accepted; sessions expire after ten minutes. The provider checks the caller UID and currently paired package signer. A receipt reports what the game says, not independent proof of a rendered frame.

## Manager updates

1989 checks for stable updates on unmetered networks, on open when due and periodically (12-hour interval, subject to Android scheduling). Setup also offers a manual check. The feed must be hosted at `https://1989.ro.to/updates/latest.json` with its matching versioned APK on that origin. The manager bounds downloads and checks size, SHA-256, package name, higher version **and matching Android signer** before showing **Install verified update**. Android controls installation and may ask for “Install unknown apps” permission. There is no silent installer. **V26.5 has a one-build preview signer.** A future public stable channel needs the same retained signing key across releases and a deployed feed. The preview does not offer itself as a compatible in-place upgrade.

## Verification and companion site

- `app.buffer.n1989`, version `26.5` (`26005`). APK SHA-256 `c6a0b8c4e5245fc70ce89ed720a009eb6c7653372ccf6721edef69f6f7dfbb4d`.
- [Android 14 CI run](https://github.com/bufferclick/1989/actions/runs/51089376244): format tests, six instrumented tests, signed-manager recording with on/off subtitle comparison, and re-download/byte verification for all six release assets. Checks include the system picker, re-pairing, report export, stale receipt rejection and acceptance/rejection of same-/different-signer test update APKs. These tests do not contact a production Firebase account or run the stock game.
- [Companion V26.5 public ZIP](https://github.com/bufferclick/1989/releases/tag/roto-v26.5): root `index.html` (Android, Windows future, compiler and Mods), `/mods/`, `/account/`, local downloads and the update feed. No publisher or operator kit. It targets [bufferclick/1989roto](https://github.com/bufferclick/1989roto); publishing a ZIP does **not** update the live site or enable Firebase Auth. Profiles are stored by UID in RTDB, never passwords.
- [Wordmark SVG](1989/art/1989-transparent.svg) · [PNG](1989/art/1989-transparent.png) · [Interface credits](1989/notices/README.md).

## Build

Use `1989/android/`, not the historical project at the repository root. With JDK 17, Gradle 8.9, Android platform 35 and build-tools 35.0.0:

```sh
gradle -p 1989/android :app:testReleaseUnitTest :app:assembleRelease
```

The [release workflow](.github/workflows/1989-apk.yml) builds, signs, tests and records the app. The non-shipping `:proof-host` and update verification fixtures are only for tests. Configure the repository Actions secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD` for retained signing. Otherwise only a preview is released. Never commit a keystore. Edition codes use `year × 1000 + update` (`26.5` → `26005`); never replace a published APK with different bytes.
