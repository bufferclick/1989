# 1989

**By Buffer · V26.2 · Android 9 and later**

1989 manages a stack of `.roto` data overlays alongside an **installed Android copy of Granny: Legacy**. It is a native Kotlin app, not a Windows port, emulator or replacement game.

[Download 1989.26.2.apk](https://github.com/bufferclick/1989/releases/download/v26.2/1989.26.2.apk) · [Release notes](https://github.com/bufferclick/1989/releases/tag/v26.2) · [Companion catalogue and compiler](https://github.com/bufferclick/1989roto)

| V26.2 release | Value |
| --- | --- |
| Android package | `app.buffer.n1989` |
| Version | `26.2` (`26002`) |
| APK SHA-256 | `56e7ff37b438f3439c8de169553caa4661f5814c0631da35d65e294d777ad6f5` |
| Build verification | [GitHub Actions](https://github.com/bufferclick/1989/actions/runs/51062167792) passed the format tests and three Android UI tests, then signed, re-downloaded and verified the published APK. The UI tests use a paired test package, not Granny gameplay. |

**Upgrading from V26.1:** both editions used one-build signing keys. Keep your original `.roto` files, uninstall V26.1, then install V26.2 and re-import. Android will not install a differently signed update in place. Uninstalling removes the manager’s private stack, not the original files.

## V26.2 · Monochrome library

The interface uses the existing white 1989 outline without its black backing. The app icon retains a black launcher tile. Download the transparent wordmark as [SVG](1989/art/1989-transparent.svg) or [PNG](1989/art/1989-transparent.png).

- **Library** shows the paired game, enabled/imported counts and the stack in priority order. The bottom **import .roto(s)** button opens **Android Files**. Tap a file, or long-press and select several. Returning without choosing a document does not change the stack.
- **Setup** pairs the game by launcher title plus confirmation, or by the signer of a selected original APK. Standard and optional Shizuku imports use the same document picker. Neither mode edits the game's APK or writes into its private storage.
- **Links** provides separate outlined, underlined buttons for [1989 Mods](https://1989.ro.to/), [1989 ROTO on GitHub](https://github.com/bufferclick/1989roto) and [1989 on GitHub](https://github.com/bufferclick/1989). The catalogue is also a bottom action on the Library screen. The three navigation buttons stay outside the scrolling content and clear the system navigation bar.

The [V26.2 files release](https://github.com/bufferclick/1989/releases/tag/roto-v26.2) holds the site ZIP, publisher HTML and text source, Android publishing kit, logo and author tools. Sign in to GitHub with access to this private repository; the downloads do not depend on a workspace preview. To publish from a 64-bit ARM phone, use the Termux instructions included with the helper, not the legacy Windows publishing executable.

## Installation and imports

1. Install Granny: Legacy separately from the [developer's Game Jolt page](https://gamejolt.com/games/grannylegacy/1011593); choose the mobile edition. Install `1989.26.2.apk` and open **1989**.
2. Confirm the installed game when its launcher title matches. If its title differs, choose **Identify from APK** and select your original APK. The installed package and signer must match. Title discovery and user confirmation are not proof of an official game signer.
3. Choose **import .roto(s)**. The Standard picker needs no Shizuku. To use the optional mode, start Shizuku, choose **Use Shizuku**, grant permission and wait for the connection. Both modes stage only the files you select into **1989's own storage**.
4. Use **Manage overlay** to enable, disable, move or remove entries. The first enabled package containing a path takes precedence. Import up to 16 packages at once and keep up to 32 in the stack. Remove an old ID before importing a replacement.

The link **1989 Mods** points to [1989.ro.to](https://1989.ro.to/). Compiler downloads, publishing tools, database setup and the format manual belong in the [1989roto companion repository](https://github.com/bufferclick/1989roto), not in the Android build.

## What reaches the game?

An enabled entry means **available in the local stack**, not “running in Granny.” A cooperating host must explicitly declare ROTO API 1 **and read the data**. The Game Jolt listing identifies a mobile edition; it does not document this API or supply a verified package/signer here. No gameplay effect, DLL execution, speedrun menu, intro removal or launch-time improvement is claimed for the stock APK. No handset gameplay test is claimed by the APK build checks.

For host developers: declare integer application metadata `app.buffer.n1989.ROTO_API=1`. After the user pairs your installation, query `content://app.buffer.n1989.overlays/v1/stack` for enabled `id`, `version`, `title` in priority order. Open named resources read-only at `content://app.buffer.n1989.overlays/v1/files/overlay/…`. The provider restricts access to the paired package UID and stored signer. The host decides which data paths it supports; there is no executable entry point.

## Build and release

Use the independent project under `1989/android/`, **not** the old Gradle project at the repository root. Install JDK 17, Gradle 8.9, Android platform 35 and build-tools 35.0.0.

```sh
gradle -p 1989/android :app:testReleaseUnitTest :app:assembleRelease
```

The release workflow is `.github/workflows/1989-apk.yml`. Use repository Actions secrets for a retained signing key: `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`. Never commit the keystore. The workflow publishes from the signing runner, without requiring GitHub Actions artifact quota.

Versions use the two-digit year and an integer update counter: `26.1`, `26.2`, …, `27.1` for the first release in 2027. Android version code is `year × 1000 + counter`. Set `1989/android/version.txt` for a new edition; Gradle, the in-app header, signer verification, workflow asset and release tag use that value. Update the changelog alongside it. Never replace an existing published APK under the same version.

Older port experiments remain in source history; they are not inputs to 1989. The superseded release objects were removed after V26.1 verification. Their Git tags were retained.
