# 1989

**By Buffer · V26.6 preview · Android 9 or later**

1989 manages `.roto` overlays on Android. **Enabled** sets a file’s place in the local load order. It does **not** mean the game displayed it. Stock Granny: Legacy Mobile 1.3.3 can be paired and opened, but did not show the example subtitle. Games that implement the ROTO interface can read and acknowledge the files.

**This update:** [Windows Site Care EXE](https://github.com/bufferclick/1989/releases/download/site-care-v26.6.1/1989-Site-Care.exe) ([instructions](1989/site-care/START-HERE.txt)) · [Website 26.6.1 / Firebase signup](https://github.com/bufferclick/1989/releases/tag/roto-v26.6.1) · [Stock 1.3.3 diagnosis and real game captures](1989/checks/results/mobile-1.3.3/v26.6/README.md). **No new Android APK**: the game menu still does not show “Legacy: Granny”.

[Download 1989.26.6.apk](https://github.com/bufferclick/1989/releases/download/v26.6/1989.26.6.apk) · [Manager recording (opt-in host)](https://github.com/bufferclick/1989/releases/download/v26.6/1989-motion.mp4) · [Download Legacy-Granny.roto](1989/mods/Legacy-Granny.roto?raw=1) · [Release notes](https://github.com/bufferclick/1989/releases/tag/v26.6)

<a href="1989/art/stock-paired-library.png"><img src="1989/art/stock-paired-library.png" width="248" alt="Black-and-white 1989 Library: Legacy: Granny enabled, stock game has no ROTO support, Open game."></a>

**Actual V26.6 manager, paired with the stock 1.3.3 release.** [Android 14 capture](https://github.com/bufferclick/1989/actions/runs/51120793871) · [Input identities and launch receipt](1989/art/stock-paired-library.json). This is the manager screen, not an in-game subtitle. [Library with a cooperating test host](1989/art/library.png).

## Use the manager

1. **Install.** Download [Granny: Legacy Mobile from OmGi](https://gamejolt.com/games/grannylegacy/1011593) separately. If Android refuses an upgrade from a differently signed manager preview, keep the original `.roto` files before reinstalling **1989 only**, then re-import them. Leave the game and its saves alone.
2. **Pair or change the game.** Open **Setup**. Confirm a detected installation, or use **Identify from APK**. After pairing, **Change game APK** is always available. The selected archive must match the package and signer of an installed, launchable copy. A matching title or signature between two local files does not establish official provenance.
3. **Import and arrange.** Tap **import .roto(s)** in Library to open Android Files. Pick up to 16 files and keep up to 32 in the library. **Edit** moves, disables or removes a row. The first enabled file at a path wins. Standard needs no service; the optional Shizuku mode stages only the selected documents. Neither writes to the game’s private directory.
4. **Launch and check.** Without ROTO support the import reports **Library only** and the button says **Open game**. An opted-in game with enabled files gets **Launch with mods**. Return to check its receipt: a launch, a file read, and confirmation by the game are distinct. A receipt is not independent proof of a visible effect.
5. **Export a report.** **Setup → Inspect an APK** works even without pairing or installing it. **Inspect paired installation** also checks installed splits. Choose **Save .txt** for package/version, signer, SDKs, launch availability, opt-in metadata, observed ABIs/engine layout and applicable local launch evidence. No code, game saves, passwords or device IDs are exported.

### Does the game APK need re-signing?

**Not for a game that already reads the files.** In that case the player imports a `.roto` and the game reads the winning resource at launch. Neither APK changes. If a developer changes bundled assets or code, the new APK needs a valid signature; a different signer normally cannot update the installed original. Signing is the install step, not the change itself. It won’t make an existing game look for `overlay/menu/subtitle.txt` or create a menu label. 1989’s APK picker identifies an installation; it does not patch, re-sign or reinstall it.

## The subtitle test

**Stock result: `Legacy-Granny.roto` imported, but did not add a subtitle to Granny: Legacy Mobile 1.3.3.** We paired the user-supplied release APK in signed 1989 v26.5 and launched it on Android 14 with the mod off, on and off again. Every main menu showed the original **GRANNY** / *legacy*. The game does not declare 1989’s ROTO interface. [Watch the 23-second comparison](1989/checks/results/mobile-1.3.3/comparison.mp4?raw=1) · [Report, full captures and package identity](1989/checks/README.md).

V26.6 was then paired by selecting the original APK, and the mod was recompiled from source. A direct cold launch and a manager cold launch both reached the real menu at 75 s; **neither added the line**. See the [15 diagnostic checks](1989/checks/results/mobile-1.3.3/v26.6/README.md), including Android import handlers, resource-overlay declarations and package identity. For maintainers there is now a [Unity scene component](1989/host/unity/README.md) that reads this path into an actual menu label. It needs an author-built game; it is not installed in the stock APK.

[The mod](1989/mods/Legacy-Granny.roto) supplies the text at `overlay/menu/subtitle.txt`. A separate [labelled test host](https://github.com/bufferclick/1989/releases/download/v26.6/1989-test-host.png) renders and acknowledges it. That confirms the file and the opt-in integration, not stock-game compatibility. Neither APK was modified for the stock comparison.

For a cooperating Android host: declare integer `app.buffer.n1989.ROTO_API=1` in the application manifest. Query `content://app.buffer.n1989.overlays/v1/stack` for the enabled `id`, `version`, `title` in priority order. Open `content://app.buffer.n1989.overlays/v1/files/overlay/…` read-only. For a launch receipt, take the `app.buffer.n1989.LAUNCH_ID` intent extra, pass it as `?launch=…` on the file URI, then call `ContentResolver.call` on the provider with method `applied`, launch ID as `arg`, and `path` in the extras **after** applying that resource. Only an open for the same launch, winning mod and stack is accepted; sessions expire after ten minutes. The provider checks the caller UID and currently paired package signer. A receipt reports what the game says, not independent proof of a rendered frame.

## Manager updates

1989 checks for stable updates on unmetered networks, on open when due and periodically (12-hour interval, subject to Android scheduling). Setup also offers a manual check. The feed must be hosted at `https://1989.ro.to/updates/latest.json` with its matching versioned APK on that origin. The manager bounds downloads and checks size, SHA-256, package name, higher version **and matching Android signer** before showing **Install verified update**. Android controls installation and may ask for “Install unknown apps” permission. There is no silent installer. **V26.6 has a one-build preview signer.** A future public stable channel needs the same retained signing key across releases and a deployed feed. The preview does not offer itself as a compatible in-place upgrade.

## Verification and companion site

- `app.buffer.n1989`, version `26.6` (`26006`). APK SHA-256 `9e277d7a52458a97b19e100a5a7efd811fa86ea6f3e1f930fea7761c3b14d614`.
- [Android 14 CI run](https://github.com/bufferclick/1989/actions/runs/51119227575): format tests, seven instrumented tests, raw monochrome checks on Library/Setup/Links and the edit dialog, signed-manager recording with on/off test-host subtitle comparison, and re-download/byte verification for all six release assets. Checks include the system picker, re-pairing, report export, stale receipt rejection and acceptance/rejection of same-/different-signer test update APKs. These tests do not contact a production Firebase account or run the stock game.
- [Companion V26.6 public ZIP](https://github.com/bufferclick/1989/releases/tag/roto-v26.6): root `index.html` (Android, Windows future, compiler and Mods), `/mods/`, `/account/`, local downloads and the update feed. No publisher or operator kit. It targets [bufferclick/1989roto](https://github.com/bufferclick/1989roto); publishing a ZIP does **not** update the live site or enable Firebase Auth. Profiles are stored by UID in RTDB, never passwords.
- [Wordmark SVG](1989/art/1989-transparent.svg) · [PNG](1989/art/1989-transparent.png) · [Interface credits](1989/notices/README.md).

### Website accounts and repository cleanup (26.6.1)

The [Windows Site Care tool](1989/site-care/README.md) previews a fixed-repo cleanup and proposes it in a PR **only on the operator's confirmation**. It does not merge into `bufferclick/1989roto`, deploy Pages/Firebase or change game files. Use the **separate** [18-file public site ZIP](https://github.com/bufferclick/1989/releases/tag/roto-v26.6.1) for a clean standalone web export, not to replace the companion repository's backend and author sources.

Signup uses a 4–15 character username, a password step with Show/Hide, Firebase Auth persistence and a private, immutable `{username, joinedAt}` profile in Realtime Database. [Real Auth + RTDB emulator/browser check](https://github.com/bufferclick/1989/actions/runs/51128651659). **Not activated on the live website by this release.** The operator must configure the public Web app identifiers, authorized domain, Email/Password provider, rules and Functions. [Setup checklist](1989roto/ops/FIREBASE.md).

## Build

Use `1989/android/`, not the historical project at the repository root. With JDK 17, Gradle 8.9, Android platform 35 and build-tools 35.0.0:

```sh
gradle -p 1989/android :app:testReleaseUnitTest :app:assembleRelease
```

The [release workflow](.github/workflows/1989-apk.yml) builds, signs, tests and records the app. The non-shipping `:proof-host` and update verification fixtures are only for tests. Configure the repository Actions secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD` for retained signing. Otherwise only a preview is released. Never commit a keystore. Edition codes use `year × 1000 + update` (`26.6` → `26006`); never replace a published APK with different bytes.
