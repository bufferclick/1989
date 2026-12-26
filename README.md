# 1989

**By Buffer · Android 9 or later**

[**Download 1989 26.18 for Android (APK)**](https://github.com/bufferclick/1989/releases/download/1989-player-v26.18/1989.apk) · [Stable release and update feed](https://github.com/bufferclick/1989/releases/tag/1989-player-v26.18) · [Optional mods](https://1989.ro.to/mods/)

**The APK is the player only.** It contains neither the game nor any mod. On a fresh install, the library starts empty. If you have stable **26.17**, open the same app online. With automatic checks on, it shows **New update available**, downloads 26.18 and enables **Update** after verification. Confirm **Update** in Android. You can also use **⋯ → Updates → Check now**. **Do not uninstall or clear data:** the update keeps your library, its priority, on/off states and the signing key for your game. [Public 26.17 → 26.18 Android update](1989/checks/results/mod-studio/v26.18/public-update.json).

Use your own Granny: Legacy Mobile 1.3.3 installation. Download a mod individually, then choose **Add mod → Choose .roto files → Sign Granny** and confirm **Install** or **Update**. Updating the player or a library entry does not change an installed game until you sign and install it again. Leave **Global settings** on to update the same signed game. [Phone instructions](1989/mod-studio/README.md) · [26.18 release and mod checks](1989/checks/results/mod-studio/v26.18/README.md).

| Optional download | What changes after signing |
|---|---|
| [Fast Intro 3.2](https://1989.ro.to/mods/fast-intro/) | Shortens the loaded intro on first play and Restart Run, then restores the normal game clock. |
| [Performance Stats 1.2](https://1989.ro.to/mods/performance-stats/) | Displays FPS and frame time in a 10sp, 50%-opaque bottom-left meter. In 26.17 the meter is two pixels higher than in 26.16, with no horizontal change. Keep pack 1.2 and re-sign the game. The milliseconds measure delivered game frames, not network ping. |
| [No Start Credits 1.1](https://github.com/bufferclick/1989/releases/download/roto-mods-26.18/No-Start-Credits.roto) | Player 26.18+. Replaces 1.0 without a second row. Skips the two game credits and shows a local loading screen during startup. |
| [Better Controls 1.0](https://github.com/bufferclick/1989/releases/download/roto-mods-26.18/Better-Controls.roto) | Player 26.18+. Move, scale and fade game controls; save the layout and sign again. |
| [TEXTURES 1.0](https://github.com/bufferclick/1989/releases/download/roto-mods-26.18/TEXTURES.roto) | Player 26.18+. Choose a compatible model for the living Granny and sign again. Use separately from Better Controls when signing. |
| [Granny Spawn Selector 1.1](https://1989.ro.to/mods/granny-spawn-selector/) | Adds **Play → Options → Granny spawn** with four stops. In 26.17, the lower control names just the selected room. Requires player 26.15 or later; download the mod separately. |
| [GrannyOptimized 1.0](https://github.com/bufferclick/1989/releases/download/roto-mods-26.17/GrannyOptimized.roto) | Separate optional graphics profile for player **26.17+**. Trade some texture and geometry detail for lower render cost. [Measured frames and limits](1989/checks/results/mod-studio/v26.17/frames.md). |

**Already have Credits 1.0?** Update the same 1989 app, keep the mod and tap the mod update count. Updating the library does not change its order or turn on an off mod. [Individual downloads, instructions and older-player compatibility](1989/mods/README.md).

[Standalone Windows compiler](https://1989.ro.to/downloads/compiler/) · [1989 field guide](https://1989.ro.to/guide/) · [Download the entire guide as .txt](https://1989.ro.to/guide/1989-guide.txt) · [Four-stop Android check](1989/checks/results/mod-studio/v26.17/release-selector.json) · [Verified live guide and mod pages](1989/checks/results/website/docs-reader/pages.json).

## Earlier regular manager: 26.8 tested candidate

1989 imports, validates and orders **`.roto`**, its custom mod filename extension. An enabled file can supply a resource to a game that reads it. “Enabled” is a library state, not proof the game displayed a mod.

[**Download the tested 26.8 candidate**](https://github.com/bufferclick/1989/actions/runs/51200344625/artifacts/17608002532) (Actions ZIP: extract `1989.26.8.apk`) · [Android update comparison](1989/checks/results/manager/v26.8/README.md) · [Last tagged manager: 26.7 preview](https://github.com/bufferclick/1989/releases/tag/v26.7)

**New in 26.8:** opening or returning to the manager checks the published manager editions. A **newer stable** manager downloads automatically; Android still asks before installing it. In the [Android 14 run](https://github.com/bufferclick/1989/actions/runs/51200344625), the signed candidate correctly found 26.7 on the public channel. In a separate same-key upgrade test, the APK downloaded once, Android installed it after confirmation, and the paired game and enabled `.roto` survived.

| First entry in the actual signed candidate | Verified download in the separate upgrade test |
| --- | --- |
| [<img src="1989/checks/results/manager/v26.8/signed-manager.png" width="192" alt="26.8 installed; 26.7 latest published manager">](1989/checks/results/manager/v26.8/signed-manager.png) | [<img src="1989/checks/results/manager/v26.8/02-downloaded.png" width="192" alt="Same-key rehearsal manager ready to install the automatically downloaded 26.8 update">](1989/checks/results/manager/v26.8/02-downloaded.png) |

**Already on the released 26.7?** Its APK does not contain this updater, and its one-build signing key differs from the candidate's. In an [actual replacement test](https://github.com/bufferclick/1989/actions/runs/51202178005), Android rejected the candidate and the installed 26.7 APK remained byte-identical. Prefer to [configure the retained manager key](1989/ops/MANAGER-RELEASE.md) before switching your daily device. To try a candidate, use a test device, or save your original `.roto` documents and note the stack order before reinstalling **1989 only**. The game and its saves do not need to be touched. Switching later from the candidate to a different stable signer will also require a manager reinstall.

## Use the manager

1. **Install.** Download [Granny: Legacy Mobile from OmGi](https://gamejolt.com/games/grannylegacy/1011593) separately. If Android refuses an upgrade from a differently signed manager preview, keep the original `.roto` files before reinstalling **1989 only**, then re-import them. Leave the game and its saves alone.
2. **Pair or change the game.** Open **Setup**. Confirm a detected installation, or use **Identify from APK**. After pairing, **Change game APK** is always available. The selected archive must match the package and signer of an installed, launchable copy. A matching title or signature between two local files does not establish official provenance.
3. **Import and arrange.** Tap **import .roto(s)** in Library to open Android Files. Pick up to 16 files and keep up to 32 in the library. **Edit** moves, disables or removes a row. The first enabled file at a path wins. Standard needs no service; the optional Shizuku mode stages only the selected documents. Neither writes to the game’s private directory.
4. **Launch and check.** Without ROTO support the import reports **Library only** and the button says **Open game**. An opted-in game with enabled files gets **Launch with mods**. Return to check its receipt: a launch, a file read, and confirmation by the game are distinct. A receipt is not independent proof of a visible effect.
5. **Export a report.** **Setup → Inspect an APK** works even without pairing or installing it. **Inspect paired installation** also checks installed splits. Choose **Save .txt** for package/version, signer, SDKs, launch availability, opt-in metadata, observed ABIs/engine layout and applicable local launch evidence. No code, game saves, passwords or device IDs are exported.

### Does the game APK need re-signing?

**Not for a game that already reads the files.** In that case the player imports a `.roto` and the game reads the winning resource at launch. Neither APK changes. If a developer changes bundled assets or code, the new APK needs a valid signature; a different signer normally cannot update the installed original. Signing is the install step, not the change itself. It won’t make an existing game look for `overlay/menu/subtitle.txt` or create a menu label. The regular manager’s **Identify from APK** picker identifies an installation; it does not change it. The separate **Title Builder** edition adds a different action: it bakes one menu-text resource into a new Unity scene node, signs the new package with your device’s key, verifies it, and exports it for normal installation.

## The subtitle test

**Verified on the re-signed copy:** [the real game rendered the example, a second authored subtitle and then the original title](1989/checks/results/title-builder/v1/README.md). Changes to the stack take effect when you **rebuild and reinstall the copy**, not by launching the original. The following are earlier tests of a different requirement: no changes to the game APK or signer.

**Verified on stock gameplay:** [two ROTO profiles moved the actual gameplay stick, persisted A across a cold launch, and restored the original with Reset](1989/checks/results/mobile-1.3.3/hud-profiles/README.md). [15-second comparison](1989/checks/results/mobile-1.3.3/hud-profiles/stock-hud-comparison.mp4?raw=1). The external lab driver reads the files and operates the game’s own editor. This is not a stock `.roto` importer or a working subtitle.

**Stock subtitle status: no verified working mod.** A [calibrated file-client and title-binding check](1989/checks/results/mobile-1.3.3/player-input-contract/README.md) found no supported player-file route to the title. The four chase-music captions are named options, not instructions for loading an audio file.

**On the actual Mobile 1.3.3 title:** the [shipped menu map](1989/checks/results/mobile-1.3.3/title-map/README.md) identifies the GRANNY image, separate `LEGACY` label, and the four-position Chase Music slider. [Tapping the title and holding its label](1989/checks/results/mobile-1.3.3/title-touch/README.md) did not open an editor; the Play control opened Options. [Programs and stock captures](1989/stock-lab/README.md).

**New experiment:** [30 alternative routes](1989/checks/mod-routes.md), [two tested lab APKs and the Lantern Shift pack](1989/checks/results/picker-lab/v1/README.md). Offering the new subtitle through Android Files **did not** add it to [stock 1.3.3 in three controlled launches](1989/checks/results/mobile-1.3.3/file-desk/README.md). The route worked in a separate playable control that actually chooses the document. The [stock music option](1989/checks/results/mobile-1.3.3/catalog-pages/shop-2.png) is a lead, not a verified player-file importer. That Files experiment did not build a modified game APK.

**Want to document what a menu does on your phone?** [1989 Playtest Log 1.1](1989/checks/results/apk-check/v1.1/README.md) combines optional APK facts, sampled visual changes from a recording you select, and your timestamped notes in `logs.txt`. No live access to the game. In a [real stock check](1989/checks/results/mobile-1.3.3/play-menu/README.md), Play opened Options and Visuals opened graphics settings; neither page showed a menu-text importer. No stock example file/location has been verified.

**The 26.8 manager did not add `Legacy: Granny` to the untouched Mobile 1.3.3 menu.** The signed candidate imported a historical subtitle test fixture. In a labelled cooperating host the extra line appeared [when enabled](1989/checks/results/manager/v26.8/1989-test-host.png) and disappeared [when disabled](1989/checks/results/manager/v26.8/1989-test-host-disabled.png).

In a separate clean emulator, the **same candidate** opened the actual stock game with the only mod **off → on → off**. All three game menus showed the built-in title and script *legacy*, without the requested extra line. The enabled report identified `buffer.legacy-granny` as the local winner, not as a game-confirmed change. [Three unedited frames and a 12-second comparison](1989/checks/results/mobile-1.3.3/v26.8/README.md) · [Enabled manager receipt](1989/checks/results/mobile-1.3.3/v26.8/02-enabled-receipt.png).

Earlier controls: [26.7 stock test](1989/checks/results/mobile-1.3.3/v26.7/README.md), [26.6 launch/import checks](1989/checks/results/mobile-1.3.3/v26.6/README.md), [26.5 comparison](1989/checks/README.md) and [LemonLoader source review](1989/checks/lemonloader.md). For a maintainer-integrated reader that loads files at runtime instead of baking them, the [Unity scene component](1989/host/unity/README.md) belongs in the maintainer's mobile menu project. It is not in the untouched stock APK.

For a cooperating Android host: declare integer `app.buffer.n1989.ROTO_API=1` in the application manifest. Query `content://app.buffer.n1989.overlays/v1/stack` for the enabled `id`, `version`, `title` in priority order. Open `content://app.buffer.n1989.overlays/v1/files/overlay/…` read-only. For a launch receipt, take the `app.buffer.n1989.LAUNCH_ID` intent extra, pass it as `?launch=…` on the file URI, then call `ContentResolver.call` on the provider with method `applied`, launch ID as `arg`, and `path` in the extras **after** applying that resource. Only an open for the same launch, winning mod and stack is accepted; sessions expire after ten minutes. The provider checks the caller UID and currently paired package signer. A receipt reports what the game says, not independent proof of a rendered frame.

## Manager updates

With **Setup → Automatic updates** on (the default), 26.8 checks each time you enter, including on a metered connection. An unmetered background job is separate. The app checks numbered manager releases on GitHub, not the repository’s generic “latest” release or the companion website’s deployed version. It verifies size, SHA-256, APK identity, higher version and matching Android signer before offering **Install verified update**. A staged copy is rechecked rather than downloaded repeatedly. Turning automatic updates off leaves the manual check in Setup.

The distributed candidate has no test-server override. The [recorded same-key upgrade](1989/checks/results/manager/v26.8/README.md) used `app.buffer.n1989.updatecheck`, not the previously released 26.7. No private key belongs in the app, Git, or a support message. [Owner signing and release procedure](1989/ops/MANAGER-RELEASE.md).

## Verification and companion site

- `app.buffer.n1989`, 26.8 (`26008`), 5,253,081 bytes. Signed candidate APK SHA-256 `04766f6628ee07238787e2cba18426f60ee34f7ba84d3f837ecbec9839e7825d`. CI did **not** create the stable `v26.8` tag. The [artifact](https://github.com/bufferclick/1989/actions/runs/51200344625/artifacts/17608002532) has 30-day retention; [device evidence and exact build identity](1989/checks/results/manager/v26.8/README.md) are kept in Git.
- [26.8 build and device tests](https://github.com/bufferclick/1989/actions/runs/51200344625): unit tests, eight instrumented tests, actual release transport, same-/different-signer verification, signed-manager Android Files import and host subtitle on/off, and an OS-approved in-place update of the separate rehearsal package. These did not access a production Firebase account.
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

The [release workflow](.github/workflows/1989-apk.yml) signs and tests the manager. Only the distribution variant goes in the tested APK; `:proof-host` and the `.updatecheck` package are non-shipping fixtures. A configured retained key is required to publish a stable version. Without it the workflow produces a tested candidate artifact, not a stable tag. Edition codes use `year × 1000 + update` (`26.8` → `26008`); never replace a published APK with different bytes.
