# Granny: Legacy — Buffer's Mobile Rust Port

An installable landscape Android **menu port**, based on the [PC Rust Edition v1.0.3 release](https://github.com/bufferclick/captest/releases/tag/v1.0.3). Get **`RustLegacy1.1.0.apk`** from [mobile releases](https://github.com/bufferclick/captest/releases/tag/mobile-1.1.0). Requires Android 7+ and an up-to-date Android System WebView.

- **Play → Options → Game Tips → Continue**: only the last step is intercepted with **Coming soon**. Both Visuals pages, difficulty descriptions, presets and purchased options are interactive. Display/renderer and gameplay preferences are saved for the future game; they do not change the Android system resolution or graphics driver.
- **Shop**: all five pages, 13 products, prices, purchase prerequisites, the half-coin toy capsule, skip animation and five item-color inventories. A new player has zero coins. As on PC, coins come from escapes; browsing the menu does not award free coins or trophies.
- **Achievements**: all 34 PC badges and descriptions across four pages. Tap a badge for a larger view. **Speedrun Leaderboard** reads categories, filters, verified times and video/run links from the public Speedrun.com API. Errors and empty categories are not populated with fake scores.
- **Language**: English, Russian, Portuguese, Spanish and Simplified Chinese, using the PC translation tables. Android Back also works in panels and dialogs. Settings, purchases and equipped skins persist locally.
- **Account**: Game Jolt sign-in, registration and the official game page open in the device browser. This APK does **not** collect game tokens, impersonate the PC client or sync local progress to Game Jolt.

## Source and testing

`app/src/main/assets/menu/scene.json` contains the actual PC title scene's UI geometry, labels, sprites and control types in its 1920×1080 reference space. The runtime lays interactive touch controls over those elements (the screens themselves are **not** clickable screenshots). The camera plates and title idle loop were captured separately with the UI hidden. [PC reference views](docs/pc-reference/) are included for layout comparisons. No game level, Unity player, Windows DLL or PC executable is in the APK.

The Android host serves the bundled files at a private app-assets origin. The menu works offline; only the leaderboard and explicit external links need internet. `profile.js` owns local state and transactions; `scene.js` paints controls; `menu.js` handles navigation and interactions; `services.js` implements the public records client.

- Run `npm ci && npm test` with Chrome installed (`CHROME_BIN` overrides `/usr/bin/google-chrome`). The tests cover phone touch navigation, both setup pages, persistence, shop transactions and locks, skins, trophies, translation, records and the final gameplay guard.
- Build locally with JDK 17, Gradle 8.9 and Android platform/build-tools 34: `gradle :app:assembleDebug`. Building the app never requires downloading the PC archive.
- To refresh the source UI data, use Python 3.11+, `pip install -r tools/requirements.txt`, then `python tools/import_pc.py path/to/granny-legacy-rust-v1.0.3.zip output-directory`. The importer checks the release digest and exports only menu resources. Review before replacing the committed mobile assets.

## Releasing an update

Bump **both** `mobileVersion` and `mobileVersionCode` in `gradle.properties`. Push an app update to `main` or dispatch **Build & Release APK** on the desired working ref. Actions runs the tests, builds the release variant, signs and verifies it, installs the signed APK on an Android emulator and walks through Continue. Only then does it publish **`RustLegacy<mobileVersion>.apk`** to the `mobile-<mobileVersion>` GitHub Release at the built commit. The original PC release is left untouched.

For upgradable builds, the repository owner should configure the Actions secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, and optionally `ANDROID_KEY_PASSWORD` using a maintained Android release keystore. Without that keystore Actions uses a one-run preview signer and labels the release accordingly. A differently signed APK requires uninstalling the old build (which clears local progress). Never commit a signing key or include it in release assets.
