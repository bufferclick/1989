# 1989

**By Buffer · V26.4 · Android 9 or later**

1989 keeps an ordered library of `.roto` overlays for an **installed Android copy of Granny: Legacy**. It does not bundle or replace the game.

[Download the APK](https://github.com/bufferclick/1989/releases/download/v26.4/1989.26.4.apk) · [Watch the interface](https://github.com/bufferclick/1989/releases/download/v26.4/1989-motion.mp4) · [Library screenshot](https://github.com/bufferclick/1989/releases/download/v26.4/1989-library.png) · [Release notes](https://github.com/bufferclick/1989/releases/tag/v26.4)

<a href="https://github.com/bufferclick/1989/releases/download/v26.4/1989-motion.mp4"><img src="1989/art/library.png" width="228" alt="1989 Library on Android with two sample overlays. Open the motion recording."></a>

## V26.4 · Mod Manager

The Library is laid out like a 2010s mod download board. Under the original wordmark, a striped file table lists the load order, author, version and enabled state. **Edit** opens a captioned action window to move, disable or remove that file. Game pairing sits below the file list. **import .roto(s)** and **1989 Mods** stay above the bottom tabs.

Switching tabs, pressing a button, adding a file and changing its priority have short transitions. Turn animations off in Android’s accessibility settings for immediate state changes. **Links** opens the catalogue and both GitHub projects.

[Transparent wordmark: SVG](1989/art/1989-transparent.svg) · [PNG](1989/art/1989-transparent.png) · [Icon and artwork credits](1989/notices/README.md)

## Install and import

1. **Upgrading from V26.1–V26.3:** keep your original `.roto` files, uninstall the old 1989 app, then install V26.4 and re-import. These builds have different one-build signers; Android cannot update them in place. Uninstalling clears the manager’s private stack, not the source documents.
2. Install the mobile edition of [Granny: Legacy](https://gamejolt.com/games/grannylegacy/1011593) separately. Install the 1989 APK, open **Setup**, and confirm the detected package. A matching launcher title alone does not prove the official signer. If the launcher title differs, use **Identify from APK**; the selected APK and the installed game must have the same signer.
3. In **Library**, tap **import .roto(s)** to open **Android Files**. Tap one package or long-press to select several. Canceling leaves the stack unchanged. Standard mode needs no service. For Shizuku, start the service, choose **Setup → Import settings → Standard → Use Shizuku**, grant permission and wait for the connection.
4. Use the row’s **Edit** button to move, disable or remove a package. The highest enabled row containing a path wins. Select up to 16 packages per import and keep up to 32 in the stack. Remove the previous copy of an ID before importing its replacement.

## What the game can read

“Enabled” means **available in the local stack**, not “running in Granny.” Both engines stage only selected documents into 1989’s own storage. Neither modifies the game APK or writes into its private directory. The stock game has not been verified to consume ROTO data. No DLL execution, intro skip, gameplay mod or launch-time improvement is claimed.

A cooperating host must declare integer application metadata `app.buffer.n1989.ROTO_API=1` and read the data. Once paired, query `content://app.buffer.n1989.overlays/v1/stack` for enabled `id`, `version`, `title` in priority order. Open resources at `content://app.buffer.n1989.overlays/v1/files/overlay/…`. The read-only provider checks the caller’s UID and paired signer; the host chooses the paths it supports.

## Verification

- Package: `app.buffer.n1989`, version `26.4` (`26004`).
- APK SHA-256: `47c20c8d45a8565c01bbf9e27a576bda4f692e10747eaf4eef4ca581f99f658e`.
- [Android build, tests and capture](https://github.com/bufferclick/1989/actions/runs/51076944044): package-format tests and three interaction tests on Android 14, including external link destinations, the system picker and cancel, multi-import, recreation, reordering, disabling and removal. The preview uses the **signed release APK**, two real test documents, and a paired fixture package, not a copy of the game. It records Android’s screen with motion enabled; it is not a mockup or gameplay footage.
- The release job re-downloads the APK, PNG and MP4 and compares them with the runner’s originals.

## Companion files

The catalogue link in the app is [1989 Mods](https://1989.ro.to/). The website, ROTO authoring manual and compiler belong to [bufferclick/1989roto](https://github.com/bufferclick/1989roto); they are not part of the APK. The [V26.4 companion files](https://github.com/bufferclick/1989/releases/tag/roto-v26.4) use the same download-board style. The website ZIP has `index.html` directly at the repository root. Publishing release assets does not update the site repository or deploy Firebase.

## Build

Use `1989/android/`, **not** the historical Gradle project at the repository root. Install JDK 17, Gradle 8.9, Android platform 35 and build-tools 35.0.0:

```sh
gradle -p 1989/android :app:testReleaseUnitTest :app:assembleRelease
```

[The Android release workflow](.github/workflows/1989-apk.yml) signs, tests, records and publishes the APK. Set the repository Actions secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD` for a retained signer. Otherwise the workflow uses a one-build key. Never commit a keystore.

`1989/android/version.txt` holds the two-digit year and update number (`26.4`, then `26.5`; first release of 2027: `27.1`). Android version code is `year × 1000 + update`. Never replace a published APK under the same version.
