# Granny Legacy for Galaxy A56 — Windows compatibility APK

**[Download Granny-Legacy-A56.apk](https://github.com/bufferclick/captest/releases/download/android-a56-compat-67abeece/Granny-Legacy-A56.apk)** ([release / checksum](https://github.com/bufferclick/captest/releases/tag/android-a56-compat-67abeece)). Install it. Open **Granny Legacy**, leave **Balanced 60** selected and tap **Start game**. Leave roughly **6 GB free before downloading** (the APK, installed app, unpacked game, runtime and initial caches). The first start takes longer: the app unpacks and verifies the game locally. **No other APK, Winlator setup, ZIP import, Accessibility service, storage permission or root is needed.** Use the primary Android profile. This is an ARM64 sideload, not a native Unity rebuild or the earlier diagnostic.

- **Menus:** tap the PC menus directly, including the game's own Play and difficulty controls. The Android launcher does not select a difficulty or load a scene.
- **In the house:** tap **Show pad** at the top. Use the stick for WASD and swipe open space for relative mouse look. **Take** sends E (interact), **Use** left mouse (use/fire), **Drop** Space, **Duck** C, **Start** F (car start), **Esc** Escape. Actions go to the Windows game; no Android replacement gameplay handlers. **Menu touch** restores absolute tapping and removes the pad's hit targets. The original serialized key fields are in [the PC scene inventory](../../../docs/pc-reference/gameplay/level1.json.gz).
- **Performance:** the presets select Vortek/Gladio + DXVK/D3D11. Balanced 60, Cooler 30 and Test 120 request 960×540; Clearer 60 requests 1280×720. Numbers are frame-rate **ceilings**. Try Cooler 30 if the phone gets warm. No measured A56 frame rate, temperature or guarantee of game compatibility.
- **Saves:** all four presets use the same private Wine prefix. The game handles its own registry preferences, progression and saves. Relaunching does not create a fresh prefix. This does **not** migrate a PC, stock Winlator or diagnostic profile. Do not clear app data or uninstall to change presets: that deletes this installation's saves. Check the signing note on the release before updating.

## Exactly what is installed

Application ID `org.grannypc`, independent of `com.winlator` and the diagnostics. This packages a source-built host from [Winlator 11.3 at d8a1a250](https://github.com/brunodev85/winlator-app/tree/d8a1a25084afa1530e76cf2739b8aa730624b7f3), Wine 10.10, Box64 0.4.4, the runtime's drivers, game-specific touch profile and the Granny Android icon. The APK embeds **the actual original release ZIP**, SHA-256 `b1e05088f85beab1eb65afa9cef7d27172cc9860d17fbdf9de8f29d437088b99`, not a URL or an exported project. The embedded player is 41 files / 2,165,821,526 bytes unpacked before the presentation change.

The private installer verifies each original file while streaming. **Only** the private playback copy of `Granny Legacy_Data/globalgamemanagers` gets a presentation override: remove `DVloperskylt3` and `GrannyLegacyReleaseSplash` from `PlayerSettings.m_SplashScreenLogos`. The build resolves the actual sprite names, checks the remaining PlayerSettings fields and compares the raw data of every other object in that bank. Original artwork, Unity logo policy, menu, shaders, assemblies, scenes and plug-in aren't replaced. The other 40 installed files match the ZIP by SHA-256. Staging directories are committed by rename only after validation. The private `D:` drive holds the game; Wine's `C:` holds its state. The Windows `.exe` runs through the same internal X server activity used by Winlator shortcuts; the launcher does not reach into another app's private storage.

## Build and verification

[APK build recipe](../../../.github/workflows/a56-compat-apk.yml) · [APK smoke checks](../../../.github/workflows/a56-compat-smoke.yml). The build uses the pinned upstream commit **and** source archive digest, JDK 17, Gradle 8.9, SDK 35, NDK 24.0.8215888 and CMake 3.22.1. Rebuild using those commands on a Linux Android build host. `configure_runtime.py` applies the launcher integration and `relocate.py` rebases fixed-width paths in the guest archives, ELF interpreter, loader cache, drivers, symlinks, native headers and provider. The Java/JNI namespace is deliberately unchanged. The launcher runs a Box64 version probe before installing the game. A setup failure stops at the launcher rather than substituting another game.

`prepare_player.py` enforces the release pin with the existing scanner. `apk_payload.py` adds the untouched ZIP as a **stored** APK asset before alignment and signing. CI verifies the signature, ARM64 ABI, package and launch activity; it reads the final APK back through the **same Java installer** the app uses, compares all 41 installed files, and checks relaunch without unpacking the payload again. The downloadable `SHA256SUMS.txt` applies to the signed APK. The runtime-source archive contains the configured upstream checkout with upstream license and credits, not the game. There is no Unity Editor/license, game source reconstruction or game-specific shader replacement in this pipeline.

### What was tested on the published file

[Signed build and installer readback](https://github.com/bufferclick/captest/actions/runs/50873610977) · [independent release checks](https://github.com/bufferclick/captest/actions/runs/50877390003). APK: **1,202,446,772 bytes**; SHA-256 `5f7ad81faf0827a4d9799d589a7edaef5ececb0c3eee71e64f51c86147658f6c`.

| Environment | Result on that APK |
|---|---|
| Android 14 x86-64 emulator | Installed and displayed **Balanced 60 / Start game**. The emulator could not execute the ARM64 Box64 child process. This is not a successful Android gameplay run. |
| Windows | Launched the bundled player with its splash override. Clicking **Play** produced the original **Options**, **Difficulty: Normal** and **Continue** lettering. [Captured title and difficulty screens](https://github.com/bufferclick/captest/actions/runs/50877390003/artifacts/17469773829). |
| Linux with AArch64 user-mode emulation | The actual relocated Box64 0.4.4 and x64 Wine 10.10 from the APK executed version probes; no rendering test. |
| Physical Galaxy A56 | Not tested. No claim about sustained FPS, heat or on-phone rendering. |

### Galaxy A56 acceptance (not an emulator score)

Check the original title → **Play** → difficulty/options → start, readable labels and house movement. Exit/relaunch and check progression. To measure displayed frame times, use `python tests/display_rate.py --package org.grannypc --list` while actually in the house. Select the **active game buffer** and use `--package org.grannypc --layer 'EXACT LAYER' --target-fps 60 --seconds 600 --out a56-balanced.json`. Use the same route for comparisons. Android buffer presents are not necessarily unique game frames. Neither an APK signature, Windows screenshot nor a launcher test establishes on-phone readability, sustained FPS or heat.
