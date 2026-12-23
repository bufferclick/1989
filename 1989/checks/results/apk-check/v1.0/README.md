# 1989 APK Check 1.0 · select an APK, save `logs.txt`

[**Download the tested checker**](https://github.com/bufferclick/1989/actions/runs/51308646644/artifacts/17651029082) (Actions ZIP; extract **`1989-APK-Check-1.0.apk`**). This is a standalone Android 9+ app, `app.buffer.n1989.apkcheck`. It does not install, replace or update 1989 or Granny. Neither needs to be installed. The checker requests no Android permissions.

1. Install and open **1989 APK Check**. Tap **Choose APK** and select your Granny: Legacy APK in Android Files, not the checker or a `.roto`. It reads one APK, not a split-install set.
2. Wait for **Report ready**, or **Partial report** if a check could not finish. Review the report on screen.
3. Tap **Save logs.txt**, choose **Downloads** or another local folder and tap **Save**. Send back **only the text file**, not the game APK. Android may number the filename if one already exists. Cancelling Save leaves the report available.

For user-visible menu changes over time, the separate [Playtest Log 1.1](../v1.1/README.md) reviews a recording you choose. It installs alongside this checker.

### What the result means

**No supported stock menu-text file or install location has been verified.** The report checks the bytes selected on *your* phone. An exact fingerprint match identifies the same APK used in the [actual stock menu test](../../mobile-1.3.3/v26.8/README.md). A different fingerprint means a different input; it doesn't establish why it differs or whether it supports mods. The signer digest identifies a certificate, not publisher endorsement.

| Android Files input | What the **exported** report said |
| --- | --- |
| [Stock Mobile 1.3.3](stock-logs.txt) | Exact reference match; no ROTO API or subtitle declaration; 0 exported document/share/link activities and 0 exported Android DocumentsProviders. 11 packaged assets, no `.roto` asset names. |
| [Declaration-only control](control-logs.txt) | Different APK; ROTO API 1 + subtitle slot advertised, 1 exported document activity, 1 exported DocumentsProvider and 1 bundled `.roto` name. This control has no game code. |
| [Non-APK text document](invalid-logs.txt) | Partial report with a fingerprint, unreadable archive; no negative manifest verdict. |

All three leave **folder or in-game import = UNKNOWN** and **subtitle rendering = NOT TESTED**. An in-game picker can operate without advertising Android file handlers. An asset name or Unity/IL2CPP layout is not a player file path. Separately, the [first-launch public-directory check](../../mobile-1.3.3/public-folders.json) saw no newly created visible folders in the sampled locations; it did not test manually created paths.

### Scope and verification

- The checker streams at most 512 MiB into a temporary private copy, hashes it, reads bounded ZIP directory names and uses Android's package and manifest readers. It counts declarations, not asset contents. It discards the temporary copy and doesn't retain a picker grant. If the selected package is Granny's and an installation is visible, it compares public package version and signer metadata only.
- No internet, broad storage, install or package-enumeration permission; no upload, device IDs, Android system log, game code execution, changes to the game, or access to private game files. The plain text export uses Android's **Create document** dialog.
- [Android 14 test run](https://github.com/bufferclick/1989/actions/runs/51308646644) · [real report preview](stock-preview.png) · [device record](device.json) · [artifact identity and digests](provenance.json). The job ran unit tests, checked the release APK's identity and permissions, installed only the signed checker, selected the actual documents and read back all three OS-created `logs.txt` files. Input selection and save cancellation were also exercised. Two earlier attempts stopped in Android Files ([save dialog](https://github.com/bufferclick/1989/actions/runs/51306717017), [file selection](https://github.com/bufferclick/1989/actions/runs/51307695183)). Neither was counted as a completed test.
- Delivered APK: **45,701 bytes**, SHA-256 `9c1617bb2837c51f0f0b0e5056137f6a30958a78d17a19345141efca72d499b8`, certificate SHA-256 `e62d69d67b297e0802554047c349164519a368fb2ec1d22d615c08958100d49a`. A checker-only, one-build signing key was used; this is not a manager update channel.
- [1.0 source](https://github.com/bufferclick/1989/tree/197667ac085b7b9bab451148c129b9d5a7d1caad/1989/apk-check) · [1.0 Android Files test](https://github.com/bufferclick/1989/blob/197667ac085b7b9bab451148c129b9d5a7d1caad/1989/apk-check/ci/device.py) · [1.0 workflow](https://github.com/bufferclick/1989/blob/197667ac085b7b9bab451148c129b9d5a7d1caad/.github/workflows/1989-apk-check.yml). Build with JDK 17, Gradle 8.9, Android platform/build-tools 35: `gradle -p 1989/apk-check testReleaseUnitTest assembleRelease` (unsigned until signed).
