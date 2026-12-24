# 1989 on Android

[**Download stable 1989 26.12 (APK)**](https://github.com/bufferclick/1989/releases/download/1989-player-v26.12/1989.apk) · [Website](https://1989.ro.to/) · [Community mods](https://1989.ro.to/mods/)

1. Install and open **1989**. Use your own Granny: Legacy Mobile 1.3.3 installation, or select its original APK through Android Files. The game is not included. Allow at least 1.4 GB of internal staging space plus room to install the separate game.
2. **Add mod → Choose .roto files**, or **Browse Community Mods** to download a mod. No examples are preinstalled. Tap a mod to turn it off or move it **up or down one place**. At each setting the highest enabled mod wins. The signing button counts only contributors.
3. **Sign Granny**. The game APK is built, signed, verified and staged privately. If Android asks, allow this app as an install source. Confirm **Install** or **Update** in the Android package installer. No broad storage access or trip to Downloads is needed. Cancel to return without installing; **Install game** retries. After successful installation, 1989 removes the temporary game APK and opens that signed game.

**Advanced settings on Home** shows the separate game's name and icon. Tap **Edit**. Blank name / **Use mod icon** follow the stack; **Original game** restores Granny’s branding even when a pack supplies its own. Choose your own image through Files. **Appearance** supports System (default), Light, and Dark. **Links and help** includes both GitHub projects, Releases, Game Jolt, the AI guide, and the mod catalogue.

**Keep your earlier 1989 apps and their data.** Each installation holds the private key for the game copies it signs. Existing games and their saves aren't migrated or overwritten by another signer. If necessary, choose **Make separate copy** for a different game ID and new saves; to keep updating the old copy use the manager that signed it.

## Updates and authors

The stable phone player checks its own channel on entry, downloads privately, verifies size, checksum, package, version and installed signing certificate, then offers **Update**. Android handles the confirmation. **⋯ → Updates** also checks manually. A one-build preview is separate from this update channel. [Buffer’s one-time private signing setup](publish/PLAYER-KEY.md).

[Windows Electron project compiler](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.12/roto-mod-compiler.exe) · [AI author guide](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.12/AI-Guide.txt) · [Fast Intro mod](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.12/Fast-Intro.roto). The compiler makes `.roto` files, not APKs. A project can change the signed game's simulation clock or vertical physics gravity via its authored folder. The player still accepts older menu/wake packs. An unbranded stack keeps Granny’s original icon and name.

**Fast Intro v3.1** (`overlay/player/intro.json`, `{"scale":20}`) starts after the gameplay scene loads, runs through the complete get-up and HUD wait, then restores the base clock. Pause → Restart Run re-arms it in the same process. A separate startup-clock mod still controls the base; with Fast Intro alone, play is at 1×. Earlier global clock and camera-only mods keep their existing behavior. Remove the old Fast Intro entry before importing v3.1 (same mod ID), then sign again. If this 1989 installation has a different game key, choose **Make separate copy** rather than uninstalling your old game. [Actual timings](../checks/results/mod-studio/day-start/paced-20x.json) · [Phone build/installer proof](../checks/results/mod-studio/v26.12/README.md).

**Performance Stats** ([download](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.12/Performance-Stats.roto)) is optional. Import it and sign again to see FPS and milliseconds per game frame in the top-right of the game. Those numbers describe delivered game images, not network or input latency. Turning it off and signing again removes the display adapter. The 20× intro has less physics catch-up pressure but still presented very few frames on the emulator; smoothness on a handset is not established.

**Keep FOV:** set it in the signed game's **Play → Visuals**, go back, and use the same player and signed game when changing the stack. Confirm **Update** in Android, not a fresh install. The [two screenshots](../checks/results/mod-studio/v26.12/README.md) both show 85f and an unchanged FPS Limit (60). A public preview and the new stable player are separate installations; to keep using the older game's settings, keep the preview that signed it. Never clear data to force an update.

## 26.13 candidate in this checkout

The download links above describe the last verified release, **26.12**. In the candidate, switch **Global settings** before signing: on keeps one signed game and its data (including changes made in play); off creates an isolated game without clearing the global game. A new global sign resets only the six stock controls’ X/Y positions. Keeping 1989 and its signing key is still essential.

The candidate meter is **bottom left**, with whole FPS and decimal milliseconds. [Pocket Menu source](../../1989roto/mods-src/pocket-menu) declares a movable menu with a +1000 local gold action. [Double Saturation source](../../1989roto/mods-src/double-saturation) requests 2× saturation of delivered game frames. These are player capabilities, not instructions inferred from filenames. See the [signed Shop and layout checks](../local-game/README.md) and the [26.13 Android device review](../checks/results/mod-studio/v26.13/README.md).

On entry, 1989 compares the library against the public mods catalogue. **“2 mods can be updated”** is an action: each validated newer revision replaces the old one at the same priority, keeping its enabled state. The publisher must provide a reviewed release; a community landing page or matching title alone never authorizes an update. After updating, sign again to use it in the game.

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
