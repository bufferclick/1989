# 1989 on Android

[**Download stable 1989 26.13 (APK)**](https://github.com/bufferclick/1989/releases/download/1989-player-v26.13/1989.apk) · [Website](https://1989.ro.to/) · [Community mods](https://1989.ro.to/mods/)

1. Install and open **1989**. Use your own Granny: Legacy Mobile 1.3.3 installation, or select its original APK through Android Files. The game is not included. Allow at least 1.4 GB of internal staging space plus room to install the separate game.
2. **Add mod → Choose .roto files**, or **Browse Community Mods** to download a mod. No examples are preinstalled. Tap a mod to turn it off or move it **up or down one place**. At each setting the highest enabled mod wins. The signing button counts only contributors.
3. **Sign Granny**. The game APK is built, signed, verified and staged privately. If Android asks, allow this app as an install source. Confirm **Install** or **Update** in the Android package installer. No broad storage access or trip to Downloads is needed. Cancel to return without installing; **Install game** retries. After successful installation, 1989 removes the temporary game APK and opens that signed game.

**Advanced settings on Home** shows the separate game's name and icon. Tap **Edit**. Blank name / **Use mod icon** follow the stack; **Original game** restores Granny’s branding even when a pack supplies its own. Choose your own image through Files. **Appearance** supports System (default), Light, and Dark. **Links and help** includes both GitHub projects, Releases, Game Jolt, the AI guide, and the mod catalogue.

**Keep your earlier 1989 apps and their data.** Each installation holds the private key for the game copies it signs. Existing games and their saves aren't migrated or overwritten by another signer. If necessary, choose **Make separate copy** for a different game ID and new saves; to keep updating the old copy use the manager that signed it.

## Update a stable player

If 26.12 is installed, **open it while online**. With automatic checks on (the default), it discovers 26.13 on the stable release channel, downloads it privately and checks size, SHA-256, package, version and installed signer. Tap **Update**, then confirm **Update** in Android. If prompted, allow installs from 1989. No prompt? Open **⋯ → Updates**. If it says **Verified v26.13 is ready to install**, tap **Update**; otherwise use **Check now**. This does not require a website login or a new signing key. A numbered preview is not on this channel. [Stable release](https://github.com/bufferclick/1989/releases/tag/1989-player-v26.13) · [tested upgrade with a 26.12 library](../checks/results/mod-studio/v26.13/upgrade-check.json) · [owner key backup](publish/PLAYER-KEY.md).

## Global settings and mod updates

Leave **Global settings** on to keep using the same signed game. Settings and progress are saved by the game during play. On a new sign only the six control positions are reset; reopening the same build does not reset a layout you just edited. Turn the switch off to make an isolated game without touching the global one. The [Android 14 test](../checks/results/mod-studio/v26.13/README.md) observed that the FOV stayed at **85f**, a **995** balance and purchase survived, and the isolated game started at **0**. It did not earn an achievement.

1989 checks its library against the public mod catalogue. Tap **“2 mods can be updated”** when available to replace the reviewed releases **in place**; it keeps their priority and on/off switches. Sign again to use the replacements. Community updates require a reviewed release, not just a matching title or a landing page.

## Mods and author tools

- [Fast Intro 3.2](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.13/Fast-Intro.roto): 20× after the gameplay scene loads, including **Pause → Restart Run**. The base clock returns at the controls. Speeding up simulation isn't a promise of smoother rendering.
- [Performance Stats 1.1](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.13/Performance-Stats.roto): whole FPS and decimal milliseconds per delivered game frame at the **bottom left**. These aren't network or input latency. Turn the mod off and sign again to hide the meter.
- [Pocket Menu](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.13/Pocket-Menu.roto): drag **Mods**, tap to open it, then tap **+1000 gold**. Check the balance in the game's Shop. The handle position itself is not saved.
- [Double Saturation](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.13/Double-Saturation.roto): 2× saturation on game images. Turning it off and signing again restores the original colour.

[Windows project compiler](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.13/roto-mod-compiler.exe) · [AI author guide](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.13/AI-Guide.txt). The compiler creates `.roto` data files, not game APKs. Save the editable project and its bundle UUID so later versions update the same mod. A mod ID, bundle UUID, game package ID and per-release file checksum serve different purposes.

## Rebuilding the Android player from source

The release [build script](ci/build.sh) derives `world.json` and `intro.json` from the exact supported APK **before** Gradle packages the assets. To assemble the same variant outside CI, with JDK 17, Android SDK build-tools 35.0.0, and the pinned UnityPy/lz4/Pillow and TypeTreeGeneratorAPI dependencies from the workflow installed, run the following from the repository root before `gradle -p 1989/android :app:assembleModstudio`. The generated recipes contain verified fields, scene structure, app-authored signals and block metadata, not the game. Never put the game APK in the repository.

```sh
export RUNNER_TEMP=/absolute/path/to/private/input-directory  # contains granny-legacy-v1.3.3.apk
apk="$RUNNER_TEMP/granny-legacy-v1.3.3.apk"; test -f "$apk"
mkdir -p 1989/android/app/build/generated/player-world
bash 1989/performance-lab/android/build.sh 1989/android/app/build/generated/player-world
python 1989/world-settings/fields.py "$apk" 1989/android/app/build/generated/player-world/world.json
python 1989/intro-lab/player_recipe.py "$apk" 1989/android/app/build/generated/player-world/world.json 1989/android/app/build/generated/player-world/intro.json
```

### Try portable settings and boot credits (26.14 side-by-side preview)

[**Download the tested preview kit**](https://github.com/bufferclick/1989/actions/runs/51644138648/artifacts/17792082439) · [test results and SHA-256](../checks/results/mobile-settings/26.14/preview-kit.json). This GitHub Actions artifact contains the separate `1989-26.14-preview.apk`, three `.roto` files and `START-HERE.txt`. It is not an OTA or the 26.13 stable download. It cannot read the stable game’s private saves. Keep your installed player and game; if the game signer differs, use **Make separate copy** to test without disturbing them.

With **Global settings** on, sign/install the global game with the new player, open it and let the game save. In 1989 choose **More options → Global settings file → Export**. Android Files suggests exactly `global.settings` (not `global.settings.json`). This is indented UTF-8 JSON. **Import** accepts your own document; fully quit and reopen the same signed game to apply it *before* Unity loads its preferences. Normal in-place updates still retain the whole private game sandbox. Do not uninstall either app to restore a document.

The document separates integers, decimals, switches and text so editing `1` never silently converts a saved Unity float to an integer. Offline option and progress names are compiled from the pinned stock literal table, with additional names observed on the signed-out mobile game. For example, `fieldOfViewDegrees: 85` means **85°**, not the game’s internal preset 5. The file covers sensitivity, controls, `goldCoins`, and recognized offline unlock flags. If other entries exist the export reports a count instead of promising it copied them. Missing supported keys mean the stock default. It is **not** a dump of every game file: unrecognized keys, online accounts/tokens, the mod library, signing keys and isolated games are not exported. Invalid files are rejected before any change. Only the actual global game signed by this installation can service the manager’s request to read/write the one chosen document. No cloud or broad storage permission.

**No Start Credits**, `overlay/start/credits.json` with `{"skip":true}`, selects a stock-specific boot playlist edit. It removes `DVloperskylt3` and `OmGiCredit_GrannyProjects`; the other entry and engine splash settings are left alone. It neither accelerates the logos nor skips the Day 1 introduction. **Performance Stats** uses a 10sp bottom-left label with 3dp horizontal padding and 50% whole-view opacity. Existing packs use the new meter when the game is signed with this player. [Cold-launch observations and meter readings](../checks/results/mobile-settings/26.14/boot-and-meter.json).

**Author handoff:** for mods targeting the current public player, give the other AI the [stable AI guide](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.13/AI-Guide.txt), your installed edition and the effect you want. Ask for editable source, the compiled `.roto`, and an in-game test. For **No Start Credits** specifically, the [editable project](../../1989roto/No-Start-Credits.1989project) and [source folder](../../1989roto/mods-src/no-start-credits) go together. From this checkout use `python 1989roto/tools/compiler.py --project 1989roto/No-Start-Credits.1989project No-Start-Credits.roto` with a new output file. The [compiled pack](../mods/No-Start-Credits.roto) requires the **26.14 player changes**; neither it nor this extra slot is part of the stable 26.13 download. Turning the mod off and signing again restores the stock boot playlist.

The preview test changed the exported `goldCoins` from 995 to 937 and `fieldOfViewDegrees` from 85 to 65. After import and cold launch the game showed both changes and kept the Shop purchase. A second export matched every one of the **37** entries in the imported document. Nine other entries were excluded on that test profile. This is evidence about this signed-out save, not a guarantee about every possible save or setting.
