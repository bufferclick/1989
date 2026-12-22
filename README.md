# 1989

**By Buffer · V26.7 preview · Android 9 or later**

**`.roto` is 1989’s custom mod filename extension.** The current format is a manifest and data files in a ZIP container. 1989 imports, validates and orders these files on Android. **Enabled** sets a file’s place in the local load order. It does **not** mean the game displayed it. Stock Granny: Legacy Mobile 1.3.3 can be paired and opened, but did not show the example subtitle. Games that implement the ROTO interface can read and acknowledge the files.

[**Download 1989.26.7.apk**](https://github.com/bufferclick/1989/releases/download/v26.7/1989.26.7.apk) · [Download Legacy-Granny.roto](https://github.com/bufferclick/1989/releases/download/v26.7/Legacy-Granny.roto) · [Release notes](https://github.com/bufferclick/1989/releases/tag/v26.7)

**New in the manager:** **Setup → Inspect paired installation** now reports whether the inspected manifest declares a subtitle reader, which enabled mod wins `overlay/menu/subtitle.txt`, and what happened on the last launch. Reading this report does not mark a mod as applied. [LemonLoader and 1989: source review](1989/checks/lemonloader.md) · [V26.7 test-host recording](https://github.com/bufferclick/1989/releases/download/v26.7/1989-motion.mp4). This is a manager APK, not a game APK or a LemonLoader installer.

<a href="1989/checks/results/mobile-1.3.3/v26.7/02-enabled-receipt.png"><img src="1989/checks/results/mobile-1.3.3/v26.7/02-enabled-receipt.png" width="248" alt="1989 v26.7 after returning from the stock game. One mod enabled; no application confirmed."></a>

**Actual v26.7 manager after opening stock Mobile 1.3.3.** This is the manager receipt, not the game menu. [See the corresponding game frame](1989/checks/results/mobile-1.3.3/v26.7/02-enabled-108.png) · [Off/on/off comparison](1989/checks/results/mobile-1.3.3/v26.7/comparison.mp4?raw=1) · [Library with an opt-in test host](1989/art/library.png).

## Use the manager

1. **Install.** Download [Granny: Legacy Mobile from OmGi](https://gamejolt.com/games/grannylegacy/1011593) separately. If Android refuses an upgrade from a differently signed manager preview, keep the original `.roto` files before reinstalling **1989 only**, then re-import them. Leave the game and its saves alone.
2. **Pair or change the game.** Open **Setup**. Confirm a detected installation, or use **Identify from APK**. After pairing, **Change game APK** is always available. The selected archive must match the package and signer of an installed, launchable copy. A matching title or signature between two local files does not establish official provenance.
3. **Import and arrange.** Tap **import .roto(s)** in Library to open Android Files. Pick up to 16 files and keep up to 32 in the library. **Edit** moves, disables or removes a row. The first enabled file at a path wins. Standard needs no service; the optional Shizuku mode stages only the selected documents. Neither writes to the game’s private directory.
4. **Launch and check.** Without ROTO support the import reports **Library only** and the button says **Open game**. An opted-in game with enabled files gets **Launch with mods**. Return to check its receipt: a launch, a file read, and confirmation by the game are distinct. A receipt is not independent proof of a visible effect.
5. **Export a report.** **Setup → Inspect an APK** works even without pairing or installing it. **Inspect paired installation** also checks installed splits. Choose **Save .txt** for package/version, signer, SDKs, launch availability, opt-in metadata, observed ABIs/engine layout and applicable local launch evidence. No code, game saves, passwords or device IDs are exported.

### Does the game APK need re-signing?

**Not for a game that already reads the files.** In that case the player imports a `.roto` and the game reads the winning resource at launch. Neither APK changes. If a developer changes bundled assets or code, the new APK needs a valid signature; a different signer normally cannot update the installed original. Signing is the install step, not the change itself. It won’t make an existing game look for `overlay/menu/subtitle.txt` or create a menu label. 1989’s APK picker identifies an installation; it does not patch, re-sign or reinstall it.

## The subtitle test

**v26.7: the mod works in the opt-in host, not in stock Mobile 1.3.3.** 1989 imported the [custom `.roto` package](1989/mods/Legacy-Granny.roto) and chose its 14-byte text resource when enabled. The [labelled test host](https://github.com/bufferclick/1989/releases/download/v26.7/1989-test-host.png) displayed `Legacy: Granny` and acknowledged it; disabling the example removed it.

On a separate clean Android 14 emulator, the **same signed APK** was paired with the unchanged stock game. I compared the real menu after cold launches with the only mod **off → on → off**. At ~108 s all three showed `GRANNY` and the original script *legacy*, without the new line. The enabled report identified the right winning file but no declared reader or acknowledgement. [Three unedited frames, 12-second video, identities and receipts](1989/checks/results/mobile-1.3.3/v26.7/README.md).

Earlier controls: [26.5 stock comparison](1989/checks/README.md) and [26.6 direct vs managed launch and public import checks](1989/checks/results/mobile-1.3.3/v26.6/README.md). For game maintainers there is a [Unity scene component](1989/host/unity/README.md) that can read this path into a menu label in an author-built game. It is not installed in the stock release.

For a cooperating Android host: declare integer `app.buffer.n1989.ROTO_API=1` in the application manifest. Query `content://app.buffer.n1989.overlays/v1/stack` for the enabled `id`, `version`, `title` in priority order. Open `content://app.buffer.n1989.overlays/v1/files/overlay/…` read-only. For a launch receipt, take the `app.buffer.n1989.LAUNCH_ID` intent extra, pass it as `?launch=…` on the file URI, then call `ContentResolver.call` on the provider with method `applied`, launch ID as `arg`, and `path` in the extras **after** applying that resource. Only an open for the same launch, winning mod and stack is accepted; sessions expire after ten minutes. The provider checks the caller UID and currently paired package signer. A receipt reports what the game says, not independent proof of a rendered frame.

## Manager updates

1989 checks for stable updates on unmetered networks, on open when due and periodically (12-hour interval, subject to Android scheduling). Setup also offers a manual check. The feed must be hosted at `https://1989.ro.to/updates/latest.json` with its matching versioned APK on that origin. The manager bounds downloads and checks size, SHA-256, package name, higher version **and matching Android signer** before showing **Install verified update**. Android controls installation and may ask for “Install unknown apps” permission. There is no silent installer. **V26.7 has a one-build preview signer.** A future public stable channel needs the same retained signing key across releases and a deployed feed. The preview does not offer itself as a compatible in-place upgrade.

## Verification and companion site

- `app.buffer.n1989`, version `26.7` (`26007`), 5,232,601 bytes. APK SHA-256 `a2f6765018dec353641996322712d4c9b7b497d424de66ab2573f9fdcde7c828`.
- [Android 14 CI run](https://github.com/bufferclick/1989/actions/runs/51186259607): format tests, seven instrumented tests, raw monochrome checks on Library/Setup/Links and the edit dialog, signed-manager recording with on/off test-host subtitle comparison, and re-download/byte verification for all six release assets. Checks include the system picker, re-pairing, report export, stale receipt rejection and acceptance/rejection of same-/different-signer test update APKs. These tests do not contact a production Firebase account or run the stock game.
- [Companion V26.6.2 public ZIP](https://github.com/bufferclick/1989/releases/tag/roto-v26.6.2): root `index.html` (Android, Windows future, compiler and Mods), `/mods/`, `/account/`, local downloads and the update feed. No publisher or operator kit. It targets [bufferclick/1989roto](https://github.com/bufferclick/1989roto); publishing a ZIP does **not** update the live site or enable Firebase Auth. Profiles are stored by UID in RTDB, never passwords.
- [Wordmark SVG](1989/art/1989-transparent.svg) · [PNG](1989/art/1989-transparent.png) · [Interface credits](1989/notices/README.md).

### Website accounts (26.6.2)

Click **Continue with GitHub**. No separate 1989 username or password. Firebase Auth identifies the GitHub account; its numeric ID and the server join date are in the private `profiles/{uid}` record. A GitHub rename doesn't create another account or transfer submissions or staff access. [Browser, Auth/RTDB and handler checks](https://github.com/bufferclick/1989/actions/runs/51139564762) ran in `demo-1989`, not against live accounts.

The [cleanup](https://github.com/bufferclick/1989roto/pull/1) and [GitHub sign-in](https://github.com/bufferclick/1989roto/pull/2) PRs are merged. For further website updates, use the [Actions preview and owner-approved PR](1989/site-care/README.md): no local Site Care install. The public SDK config is included. A GitHub repository update does **not** deploy Firebase rules/Functions or grant moderator access. [Firebase setup and owner role](1989roto/ops/FIREBASE.md).

## Build

Use `1989/android/`, not the historical project at the repository root. With JDK 17, Gradle 8.9, Android platform 35 and build-tools 35.0.0:

```sh
gradle -p 1989/android :app:testReleaseUnitTest :app:assembleRelease
```

The [release workflow](.github/workflows/1989-apk.yml) builds, signs, tests and records the app. The non-shipping `:proof-host` and update verification fixtures are only for tests. Configure the repository Actions secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD` for retained signing. Otherwise only a preview is released. Never commit a keystore. Edition codes use `year × 1000 + update` (`26.7` → `26007`); never replace a published APK with different bytes.
