# 1989 on Android

[**Download 1989 26.10 (APK)**](https://github.com/bufferclick/1989/releases/download/1989-player-preview-v26.10/1989.apk) · [Website](https://1989.ro.to/) · [Community mods](https://1989.ro.to/mods/)

1. Install and open **1989**. Use your own Granny: Legacy Mobile 1.3.3 installation, or select its original APK through Android Files. The game is not included. Allow at least 1.4 GB of internal staging space plus room to install the separate game.
2. **Add mod → Choose .roto files**, or **Browse Community Mods** to download a mod. No examples are preinstalled. Tap a mod to turn it off or move it **up or down one place**. At each setting the highest enabled mod wins. The signing button counts only contributors.
3. **Sign Granny**. The game APK is built, signed, verified and staged privately. If Android asks, allow this app as an install source. Confirm **Install** or **Update** in the Android package installer. No broad storage access or trip to Downloads is needed. Cancel to return without installing; **Install game** retries. After successful installation, 1989 removes the temporary game APK and opens that signed game.

**Advanced settings on Home** shows the separate game's name and icon. Tap **Edit**. Blank name / **Use mod icon** follow the stack; **Original game** restores Granny’s branding even when a pack supplies its own. Choose your own image through Files. **Appearance** supports System (default), Light, and Dark. **Links and help** includes both GitHub projects, Releases, Game Jolt, the AI guide, and the mod catalogue.

**Keep your earlier 1989 apps and their data.** Each installation holds the private key for the game copies it signs. Existing games and their saves aren't migrated or overwritten by another signer. If necessary, choose **Make separate copy** for a different game ID and new saves; to keep updating the old copy use the manager that signed it.

## Updates and authors

The stable phone player checks its own channel on entry, downloads privately, verifies size, checksum, package, version and installed signing certificate, then offers **Update**. Android handles the confirmation. **⋯ → Updates** also checks manually. A one-build preview is separate from this update channel. [Buffer’s one-time private signing setup](publish/PLAYER-KEY.md).

[Windows Electron project compiler](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.10/roto-mod-compiler.exe) · [AI author guide](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.10/AI-Guide.txt) · [Fast Intro mod](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.10/Fast-Intro.roto). The compiler makes `.roto` files, not APKs. A project can change the signed game's simulation clock or vertical physics gravity via its authored folder. The player still accepts older menu/wake packs. An unbranded stack keeps Granny’s original icon and name.

[Stock vs 4× day-start timing and responsive HUD](../checks/results/mod-studio/day-start/README.md#actual-game-clock-2610-not-the-previous-camera-pack) · [previous 26.9 device test](../checks/results/mod-studio/v26.9/README.md). Fast Intro uses the game's clock, not modified bed camera clips. It doesn't reset automatically when the intro ends.

## Rebuilding the Android player from source

The release [build script](ci/build.sh) derives `world.json` from the exact supported APK **before** Gradle packages the assets. To assemble the same variant outside CI, with the pinned UnityPy/lz4 dependencies installed, run the following from the repository root before `gradle -p 1989/android :app:assembleModstudio`. The generated file has only verified field positions, block layouts/digests and headers. Never put the game APK in the repository.

```sh
mkdir -p 1989/android/app/build/generated/player-world
python 1989/world-settings/fields.py /path/to/your/granny-legacy-v1.3.3.apk 1989/android/app/build/generated/player-world/world.json
```
