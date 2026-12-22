# 1989

**By Buffer · V26.3 · Android 9 or later**

1989 keeps an ordered library of `.roto` overlays for an **installed Android copy of Granny: Legacy**. It does not bundle or replace the game.

[Download the APK](https://github.com/bufferclick/1989/releases/download/v26.3/1989.26.3.apk) · [Watch the interface](https://github.com/bufferclick/1989/releases/download/v26.3/1989-motion.mp4) · [Library screenshot](https://github.com/bufferclick/1989/releases/download/v26.3/1989-library.png) · [Release notes](https://github.com/bufferclick/1989/releases/tag/v26.3)

<a href="https://github.com/bufferclick/1989/releases/download/v26.3/1989-motion.mp4"><img src="1989/art/library.png" width="228" alt="1989 Library on Android with two sample overlays. Open the motion recording."></a>

## This edition

The white 1989 wordmark sits above a black-and-white Library. A light index card shows the number of overlays, free slots and game connection. The numbered rows beneath it are the actual load order. **Import .roto(s)** and **1989 Mods** stay at the bottom, outside the scrolling list. **Links** opens the catalogue and both GitHub projects.

Tabs slide between pages while the selection moves along the bottom bar. Buttons press in and release; newly imported rows enter the stack, existing rows move to their new positions, and the counter changes with the import. Tap a row’s **•••** button for its action sheet. Turn animations off in Android’s accessibility settings for immediate state changes.

[Transparent wordmark: SVG](1989/art/1989-transparent.svg) · [PNG](1989/art/1989-transparent.png) · [Font and icon credits](1989/notices/README.md)

## Install and import

1. **Upgrading from V26.1 or V26.2:** keep your original `.roto` files, uninstall the old 1989 app, then install V26.3 and re-import. These builds have different one-build signers; Android cannot update them in place. Uninstalling clears the manager’s private stack, not the source documents.
2. Install the mobile edition of [Granny: Legacy](https://gamejolt.com/games/grannylegacy/1011593) separately. Install the 1989 APK, open **Setup**, and confirm the detected package. A matching launcher title alone does not prove the official signer. If the launcher title differs, use **Identify from APK**; the selected APK and the installed game must have the same signer.
3. In **Library**, tap **import .roto(s)** to open **Android Files**. Tap one package or long-press to select several. Canceling leaves the stack unchanged. Standard mode needs no service. For Shizuku, start the service, choose **Setup → Import engine → Use Shizuku**, grant permission and wait for the connection.
4. Use the row menu to move, disable or remove a package. The highest enabled row containing a path wins. Select up to 16 packages per import and keep up to 32 in the stack. Remove the previous copy of an ID before importing its replacement.

## What the game can read

“Enabled” means **available in the local stack**, not “running in Granny.” Both engines stage only selected documents into 1989’s own storage. Neither modifies the game APK or writes into its private directory. The stock game has not been verified to consume ROTO data. No DLL execution, intro skip, gameplay mod or launch-time improvement is claimed.

A cooperating host must declare integer application metadata `app.buffer.n1989.ROTO_API=1` and read the data. Once paired, query `content://app.buffer.n1989.overlays/v1/stack` for enabled `id`, `version`, `title` in priority order. Open resources at `content://app.buffer.n1989.overlays/v1/files/overlay/…`. The read-only provider checks the caller’s UID and paired signer; the host chooses the paths it supports.

## Verification

- Package: `app.buffer.n1989`, version `26.3` (`26003`).
- APK SHA-256: `9abaf73bf50cc2f4b797a625b89ea2d0f30867b997809f1f286362e4d042d2c2`.
- [Android build, tests and capture](https://github.com/bufferclick/1989/actions/runs/51071577929): package-format tests and three interaction tests on Android 14, including external link destinations, the system picker and cancel, multi-import, recreation, reordering, disabling and removal. The preview uses the **signed release APK**, two real test documents, and a paired fixture package, not a copy of the game. It records Android’s screen with motion enabled; it is not a mockup or gameplay footage.
- The release job re-downloads the APK, PNG and MP4 and compares them with the runner’s originals.

## Companion files

The catalogue link in the app is [1989 Mods](https://1989.ro.to/). The website, ROTO authoring manual and compiler belong to [bufferclick/1989roto](https://github.com/bufferclick/1989roto); they are not part of the APK. The [companion files release](https://github.com/bufferclick/1989/releases/tag/roto-v26.2) remains available separately.

## Build

Use `1989/android/`, **not** the historical Gradle project at the repository root. Install JDK 17, Gradle 8.9, Android platform 35 and build-tools 35.0.0:

```sh
gradle -p 1989/android :app:testReleaseUnitTest :app:assembleRelease
```

[The Android release workflow](.github/workflows/1989-apk.yml) signs, tests, records and publishes the APK. Set the repository Actions secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD` for a retained signer. Otherwise the workflow uses a one-build key. Never commit a keystore.

`1989/android/version.txt` holds the two-digit year and update number (`26.3`, then `26.4`; first release of 2027: `27.1`). Android version code is `year × 1000 + update`. Never replace a published APK under the same version.
