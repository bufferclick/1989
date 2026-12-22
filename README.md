# 1989

**By Buffer · V26.1 · Android 9 and later**

1989 manages a stack of `.roto` data overlays alongside an **installed Android copy of Granny: Legacy**. It is a native Kotlin app, not a Windows port, emulator or replacement game.

[Download 1989.26.1.apk](https://github.com/bufferclick/1989/releases/download/v26.1/1989.26.1.apk) · [Release notes](https://github.com/bufferclick/1989/releases/tag/v26.1) · [Companion catalogue and compiler](https://github.com/bufferclick/1989roto)

| V26.1 release | Value |
| --- | --- |
| Android package | `app.buffer.n1989` |
| Version | `26.1` (`26001`) |
| APK SHA-256 | `f1022c248cf3f79ae57605c203a420d913c0de16f012b90d428281ed8c768dfe` |
| Build verification | [GitHub Actions](https://github.com/bufferclick/1989/actions/runs/51050149859) ran JVM format tests, built and signed the APK, checked its identity, downloaded the published asset and verified the bytes and signature. |

**Signing note:** V26.1 used a one-build signing key. A future APK signed with a different key requires uninstalling this one first. That removes its private stack. Keep your original `.roto` files.

## Use the overlay desk

1. Install Granny: Legacy separately from the [developer's Game Jolt page](https://gamejolt.com/games/grannylegacy/1011593); choose the mobile edition. Install `1989.26.1.apk` and open **1989**.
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

The release workflow is `.github/workflows/1989-apk.yml`. Use repository Actions secrets for a retained signing key: `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`. Never commit the keystore. The V26.1 workflow publishes from the signing runner, without requiring GitHub Actions artifact quota.

Versions use the two-digit year and an integer update counter: `26.1`, `26.2`, …, `27.1` for the first release in 2027. Android version code is `year × 1000 + counter`. For each new release update app version/labels, signer checks, workflow tag/asset and changelog together. Never replace an existing published APK under the same version.

Older port experiments remain in source history; they are not inputs to 1989. The superseded release objects were removed after V26.1 verification. Their Git tags were retained.
