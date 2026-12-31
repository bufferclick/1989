# 1989 on Android

[**Download the stable Android player**](https://github.com/bufferclick/1989/releases/download/1989-player-v26.22/1989.apk) · [Website](https://1989.ro.to/) · [Community mods](https://1989.ro.to/mods/)

**[26.22 is public](26.22.md).** Known issue: Play may not open Options after restoring settings or resetting the renderer. Quiet startup and the title Mod Menu are built in. [Download Unlock All and Custom Music separately](../mods/README.md). [26.22 release and update evidence](../checks/results/mod-studio/v26.22/README.md).

1. Install and open **1989**. Use your own Granny: Legacy Mobile 1.3.3 installation, or select its original APK through Android Files. The game is not included. 26.22 requires Android 8 (API 26) or later. Keep internal space available for signing and installing the separate game.
2. **Add mod → Published mods** opens the in-app catalogue. Search or choose a category, tap **Details**, then **Install**. The mod goes straight into the private library. **Choose .roto files** still imports your own files. On the older 26.18 APK, **Download published mods** opens a browser download instead. No examples are preinstalled. Tap a mod to turn it off or move it **up or down one place**. At each setting the highest enabled mod wins. The signing button counts only contributors.
3. **Sign Granny**. The game APK is built, signed, verified and staged privately. If Android asks, allow this app as an install source. Confirm **Install** or **Update** in the Android package installer. No broad storage access or trip to Downloads is needed. Cancel to return without installing; **Install game** retries. After successful installation, 1989 removes the temporary game APK and opens that signed game.

**Advanced settings on Home** shows the separate game's name and icon. Tap **Edit**. Blank name / **Use mod icon** follow the stack; **Original game** restores Granny’s branding even when a pack supplies its own. Choose your own image through Files. **Appearance** supports System (default), Light, and Dark. **Links and help** includes both GitHub projects, Releases, Game Jolt, the author guide, and the mod catalogue.

**Keep your earlier 1989 apps and their data.** Each installation holds the private key for the game copies it signs. Existing games and their saves aren't migrated or overwritten by another signer. A deliberately separate copy starts with new saves; **Make separate copy** is not a recovery action. To keep updating the old copy, use the player that signed it.

## If signing or installation fails on an older phone

- **Before Android shows its installer:** in 1989, tap the status message to read the whole error. Note the mod names and whether the source is the installed original or a file. A split installer, a previously signed game copy and a different game release are not the original Mobile 1.3.3 APK.
- **In Android’s installer:** the APK has already been signed. Note the installer’s exact message and whether it describes a new installation or an update. Space for signing is separate from space to install. Do not uninstall the game or player to get around a signer conflict.
- **After installation:** the original game contains ARMv7 and ARM64 native code and the game renderer uses OpenGL ES 3. Signing a file does not add a CPU or graphics backend to the game. A playable title is a separate check.

A phone model, Android/EMUI version and the exact failing step are enough to start investigating. No key, account, full log or save file is needed. [26.22 compatibility results and known issues](26.22.md) distinguish emulator checks from handset support.

## Earlier: mods introduced with 26.18

[Historical 26.18 downloads](../mods/README.md#historical-using-player-2618). On 26.18–26.19, if you already have Credits 1.0, keep it and tap the mod update count on Home. Its enabled state and position stay unchanged. You can import all three files together. On 26.18 specifically, choose between TEXTURES and Better Controls; for TEXTURES also turn off menu subtitle, scoped intro and room selector. Neither updating a mod nor installing the player update changes the installed game until you sign and confirm Android's game update.

[Release, player update and separate mod import checks](../checks/results/mod-studio/v26.18/README.md) · [Skin picker and model requirements](../skin-studio/README.md) · [Control editor](../control-studio/README.md).

## Earlier: signing with 26.17

- **Granny Spawn Selector:** [actual Options screenshot](../checks/results/mobile-1.3.3/room-captions/options.jpg) · [all four rendered captions and observed spawn positions](../checks/results/mobile-1.3.3/room-captions/observations.json). The new independent rail was at y=513 vs y=434 for Item Preset on the 1440×720 test screen. The [released player also played all four stops and restored stock](../checks/results/mod-studio/v26.17/release-selector.json).
- **No Start Credits:** [cold-launch recording measurements](../checks/results/mobile-settings/26.17/boot.json). The signed game skipped the two credit sprites and reached a matched title in 11.69 s versus 19.43 s stock in this comparison. The Unity wordmark was still visible (10 vs 8 positive samples at 6 Hz). Requesting 0.04 s for its playlist entry **did not** make Unity or the loader 50× faster.
- **[GrannyOptimized .roto](https://github.com/bufferclick/1989/releases/download/roto-mods-26.17/GrannyOptimized.roto):** [separate GO project, tradeoffs and test protocol](../optimization-lab/README.md). The stock FPS slider has [six actual labels](../checks/results/mobile-1.3.3/frame-limits/captions.json); its highest is 144, not uncapped. The graphics profile does not change the FPS cap. It requires player 26.17+. [Off/on measurements on the issued player](../checks/results/mod-studio/v26.17/frames.md).
- **Performance Stats:** the released player keeps the horizontal margin and increases the bottom inset by **two physical pixels**. [Matched gameplay glyphs](../checks/results/mobile-settings/26.17/corrected-meter.json) moved dx=0, dy=−2 on the API 34 test screen. That historical 26.17 change required a new signed game host; the Stats 1.2 pack itself has not changed. In an updated 26.21 game, selecting Auto or OpenGL ES 3 needs a restart, not a sign.

## Update a stable player

Open your existing stable player online with automatic checks on. When a newer stable APK is available, the player announces **New update available** and downloads it. Tap **Update** after verification, then confirm Android’s **Update**. For a manual check, use **⋯ → Updates → Check now**. Installing the current signed APK over the existing player also works. **Do not uninstall 1989 or clear its data.** A fresh installation starts empty; an update keeps the library, its order, enabled states and local game signer. The player update does not change the game already installed. To apply a new mod or game host, **Sign Granny** for the same recognized game and confirm Android’s game **Update**. Changing **Rendering API** in an already updated 26.21 game only needs a cold restart, not another sign. Previously issued numbered previews are not on this channel. New player editions are [stable only](publish/STABLE.md).

Earlier checks: [26.17 public APK and update-feed verification](../checks/results/mod-studio/v26.17/publication.json) · [Real 26.16 → 26.17 Android update](../checks/results/mod-studio/v26.17/public-update.json) · [owner key backup](publish/PLAYER-KEY.md).

**When does the notice appear?** 26.15 offers **Update 1989?** after a newer APK has downloaded and verified. Starting in 26.16, **New update available** appears as soon as a newer stable version is discovered. Downloading is automatic, but **Update** stays disabled until verification and Android still asks for confirmation. [Updater check](../checks/results/mod-studio/v26.16/README.md).

### Two 1989 icons and no update pop-up?

Open **⋯ → Updates** in each app. Both icons can say **1989**, but the screens tell them apart:

- **“This is a side-by-side preview”** identifies the numbered preview. It has its own library and does not receive player updates. Installing its APK again will not update the stable app.
- **“Installed: 26.20” or earlier** in your original app: open it online with auto-check on, or tap **Check now**. A newer stable player is an in-place **Update**; cancel if Android offers to **Install** a second app instead.
- **“Installed: 26.22”** is the updated player. Its game-host changes apply only after you sign for the correct installed copy and approve Android’s game **Update**.

Keep the app that holds your mods and signs your game. **Do not uninstall it or clear its data** to try to get an update. A stable update must use the existing Android package ID and signing key; there is no setting that converts a preview into one.

## Global settings and mod updates

Leave **Global settings** on to keep using the same signed game. Settings and progress are saved by the game during play. In 26.18, global re-signs preserve control positions and sensitivity. Public 26.17 resets the six positions between signs. Turn the switch off to make an isolated game without touching the global one. The [Android 14 test](../checks/results/mod-studio/v26.13/README.md) observed that the FOV stayed at **85f**, a **995** balance and purchase survived, and the isolated game started at **0**. It did not earn an achievement.

1989 checks its library against the [public mod catalogue](https://1989.ro.to/mods/). On Home, 26.18 shows **1 mod can be updated** or, for example, **2 mods can be updated**. Only the affected rows have **update available** under the name and author (uppercase on issued 26.17). With no matching newer versions, neither the count nor the badges appear. Tap the count to update. This updates the library entries in place and keeps their priority and on/off switches. **Sign Granny** again and confirm **Update** in Android to change the installed game. In the [public Android 14 test](../checks/results/mod-studio/v26.14/public-game.json), neither updating the player nor replacing Stats 1.1 with 1.2 changed a byte of the installed game before that last step. Community updates require a reviewed release, not just a matching title or a landing page.

### If progress is missing or Unity reports “Unable to initialize the Unity Engine Gfx API”

Stop before signing again. **Keep both 1989 and every installed game copy.** Do not clear storage, create another copy, uninstall, or import a document to diagnose this. Global settings is an **update target**, not a backup service. The original game and each separately installed copy have their own private data. Another icon with the same label is not necessarily the same package. A graphics error does not tell you whether a save was deleted.

* In **26.20 or 26.21**, if **⋯ → Global settings file → Export** is available, use Android Files to save under a **new name**. Export asks the selected installed game for supported entries without launching Unity. Never overwrite an earlier export. It covers some local progress (such as Shop balance and purchases), not every game or account file. If export is unavailable, stop. Do not sign or import merely to make Export appear.
* Note the selected **Game copy ID** under **Game file** and whether Android previously offered **Install** or **Update**. Compare with the copy you actually played, without launching or removing either. No signing keys, accounts or full save files are needed to report that information.
* **In 26.21:** Home names the selected package. **⋯ → Installed game copies** lets you inspect each copy’s ID, signer relationship, first install and last app update **without selecting or opening it**. Those dates are not save dates. **Close** keeps the current selection. Only **Select copy** changes the target, and only for a game signed by this player. A repaired game discards a stale Vulkan request before Unity starts; the pinned 1.3.3 build lists only OpenGL ES 3. Android supporting Vulkan is not enough. The in-player renderer reset, where supported by the installed game, changes only that game's renderer option. These features are *not* present in the issued 26.20 APK and cannot recover data previously deleted by Android.

A [disposable Android 14 test](../checks/results/working-player/post-26.20/README.md#did-an-existing-game-keep-its-progress) started from a populated public 26.20 game and kept 937 coins and its Grandpa purchase across the two in-place updates. The [public 26.20 → 26.21 replay](../checks/results/mod-studio/v26.21/public-game-upgrade.json) separately retained that populated wallet and reached playable gameplay after the OTA. Neither test is a diagnosis or recovery of a handset save.

## Does each new mod need a player update?

No. A `.roto` file tells 1989 what to change; the player knows how to apply those instructions to the supported game (Granny: Legacy Mobile 1.3.3). A pack that uses existing features—say, a new menu using the existing buttons and actions—can ship without a new Android player. Signing and installing the game to apply that pack is **not** an update to 1989.

The mod version and the minimum player version are separate. **Performance Stats 1.2 · player 26.14+** means the same `.roto` works on 26.14 and 26.15: it enables a meter that the player supplies. **Granny Spawn Selector 1.1 · player 26.15+** has a higher minimum because 26.14 does not know how to add the four-room selector to Options. The `+` is a minimum, not a requirement to replace the mod every time the player updates.

## Mods and author tools

The [mods catalogue](https://1989.ro.to/mods/) lists optional `.roto` files individually. Neither the Android player nor the Windows editor comes with any mods.

- [**Fast Intro 3.2**](https://1989.ro.to/mods/fast-intro/): speeds up the loaded introduction, including **Pause → Restart Run**, then returns to the normal clock. It does not raise the FPS cap.
- [**Performance Stats 1.2**](https://1989.ro.to/mods/performance-stats/): FPS and decimal milliseconds per delivered game frame, not network latency. Pack v1.2 works with 26.14+. Re-sign with 26.15 to move the same meter two pixels right without changing its size or opacity. Turn the mod off and sign again to hide it.
- **Archived, for 26.18–26.19 only:** [No Start Credits 1.1](https://github.com/bufferclick/1989/releases/download/roto-mods-26.18/No-Start-Credits.roto): skips the two game credits and presents a local loading screen during startup. In 26.20 this is built in without a pack. For players 26.14–26.17, [the original 1.0 file](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.15/No-Start-Credits.roto) skips the game credits but leaves the Unity wordmark visible.
- [**Granny Spawn Selector 1.1**](https://1989.ro.to/mods/granny-spawn-selector/): download the standalone `.roto` for **26.15+**. Update the player first if you have 26.14.

[Windows project editor](https://1989.ro.to/downloads/compiler/) · [Complete field guide](https://1989.ro.to/guide/). The compiler creates `.roto` data files, not game APKs. Keep the editable project and its bundle UUID so later versions update the same mod.

## What changed in 26.15

[**Tested APK, separate `.roto`, install steps and exact Android results**](../checks/results/mod-studio/v26.15/README.md). This is the permanent, owner-signed player on the public update channel.

- The ordinary player now understands [Granny Spawn Selector](../mods/Granny-Spawn-Selector.roto). Import the separate `.roto` in Files, sign and confirm Android’s install/update. In the game, **Play → Options → Granny spawn** has four stops: **1 Basement, 2 Living room, 3 Bedroom, 4 Middle floor (stair landing)**. Item Preset is a different slider. Turn the mod off and sign again for stock behavior.
- Each library row shows its own icon and **By _creator_**, including off and skipped rows. A pack can supply `overlay/library/icon.png` without changing the game's launcher icon. Older files use known catalogue art, their own launcher artwork, or their title initial. The creator is the pack's credit, not a verified account. **View on GitHub** opens [the player repository](https://github.com/bufferclick/1989).
- The frame meter moves **two physical pixels right**, not up. No Start Credits still skips the DVloper and OmGi slides only. Turning off both the native splash and the Android launch metadata [still showed the Unity wordmark on a cold launch](https://github.com/bufferclick/1989/actions/runs/51674859733). No engine patch or replacement splash is included. Sign again to apply a changed player or pack.
- The [offline AI author guide](../../1989roto/Ai%20knowledge.readme) includes literal example files, a standalone Python packer, version checks and an in-game test. No repository access is needed for the worked example.

## Rebuilding the Android player from source

Use the [source map and clean build instructions](../README.md). The [build script](ci/build.sh) compiles the in-game adapter and prepares **all** profiles, including controls, TEXTURES and mixed layouts, before assembling the Android player. No game, signing key or prebuilt player APK is checked in as a substitute for source.

### Portable settings and boot credits (26.14)

The [side-by-side Android test](../checks/results/mobile-settings/26.14/boot-and-meter.json) was an isolated test of these controls, not an update for stable installations. Install the standalone stable APK for updates; get optional mods separately. Do not uninstall the manager or your game.

With **Global settings** on, sign/install the global game with the new player, open it and let the game save. In 1989 choose **More options → Global settings file → Export**. Android Files suggests exactly `global.settings` (not `global.settings.json`). This is indented UTF-8 JSON. **Import** accepts your own document; fully quit and reopen the same signed game to apply it *before* Unity loads its preferences. Normal in-place updates still retain the whole private game sandbox. Do not uninstall either app to restore a document.

The document separates integers, decimals, switches and text so editing `1` never silently converts a saved Unity float to an integer. Offline option and progress names are compiled from the pinned stock literal table, with additional names observed on the signed-out mobile game. For example, `fieldOfViewDegrees: 85` means **85°**, not the game’s internal preset 5. The file covers sensitivity, controls, `goldCoins`, and recognized offline unlock flags. If other entries exist the export reports a count instead of promising it copied them. In public 26.20, importing an incomplete file can reset missing supported keys. In 26.21 a newly signed game applies only entries present in the file; the player offers export only against older game hosts. It is **not** a dump of every game file: unrecognized keys, online accounts/tokens, the mod library, signing keys and isolated games are not exported. Invalid files are rejected before any change. Only the actual global game signed by this installation can service the manager’s request to read/write the one chosen document. No cloud or broad storage permission.

**In released 26.14**, No Start Credits, `overlay/start/credits.json` with `{"skip":true}`, selects a stock-specific boot playlist edit. It removes `DVloperskylt3` and `OmGiCredit_GrannyProjects`; the other entry and engine splash settings are left alone. It neither accelerates the logos nor skips the Day 1 introduction. **Performance Stats** uses a 10sp bottom-left label with 3dp horizontal padding and 50% whole-view opacity. Existing packs use the new meter when the game is signed with this player. [Cold-launch observations and meter readings](../checks/results/mobile-settings/26.14/boot-and-meter.json).

**Author handoff:** give your author the [field guide](https://1989.ro.to/guide/), your installed edition and the effect you want. Ask for editable source, the compiled `.roto`, and an in-game test. For historical **No Start Credits**, use the [26.19 project](https://github.com/bufferclick/1989/blob/1989-player-v26.19/1989roto/No-Start-Credits.1989project) in its matching source tag. Turning this mod off restored the stock boot playlist there; quiet start is compulsory in 26.20.

The preview test changed the exported `goldCoins` from 995 to 937 and `fieldOfViewDegrees` from 85 to 65. After import and cold launch the game showed both changes and kept the Shop purchase. A second export matched every one of the **37** entries in the imported document. Nine other entries were excluded on that test profile. This is evidence about this signed-out save, not a guarantee about every possible save or setting.
