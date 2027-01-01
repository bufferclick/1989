# 1989 mod downloads

## Public: player 26.23

[Update 1989 for Android](https://github.com/bufferclick/1989/releases/download/1989-player-v26.23/1989.apk) · [Player guide](../mod-studio/26.23.md) · [Public Android verification](../checks/results/mod-studio/v26.23/README.md).

| Individual download | What it changes |
| --- | --- |
| [No Annoying Controls 1.0](https://github.com/bufferclick/1989/releases/download/roto-mods-26.23/No-Annoying-Controls.roto) | A drag that starts on a gameplay button stays with that button. A separate look still works. |
| [Dynamic Joystick 1.0](https://github.com/bufferclick/1989/releases/download/roto-mods-26.23/Dynamic-Joystick.roto) | Adds a configurable movement zone, initially the bottom-left quarter. Keeps the original joystick. |
| [Better Controls 1.1](https://github.com/bufferclick/1989/releases/download/roto-mods-26.23/Better-Controls.roto) | The full-viewport editor shows appearance controls for the selected button. Reset asks for confirmation. |

Use **Add mod → Published mods** for catalogue installation or **Choose .roto files** for downloaded files. Accept a mod replacement only if you want it. Sign for the same game copy and confirm Android’s game **Update** separately.

## Earlier: player 26.21

[**Update the 1989 player**](https://github.com/bufferclick/1989/releases/download/1989-player-v26.21/1989.apk) · [Installation and game settings](../mod-studio/26.21.md) · [Verified Android upgrade and downloads](../checks/results/mod-studio/v26.21/README.md). Keep both installed apps and their data.

These two 1.0 mods require **26.20 or later**. In **Add mod → Published mods**, find each one, open **Details** and tap **Install**. Alternatively, download either or both files and use **Add mod → Choose .roto files**. Leave Global settings on, tap **Sign Granny** and accept Android’s game **Update**.

| Individual download | What to do in the signed game |
| --- | --- |
| [Unlock-All.roto](https://github.com/bufferclick/1989/releases/download/roto-mods-26.20/Unlock-All.roto) | **Mod Menu → Unlock All → Unlock missing items**. Choose inventory colours, coin-shop purchases, or both. Already owned items, coins and equipped colours stay unchanged. |
| [Custom-Music.roto](https://github.com/bufferclick/1989/releases/download/roto-mods-26.20/Custom-Music.roto) | **Mod Menu → Custom Music → Tracks and spider chase**. In 26.21 use Files to choose a supported song (including MP3, FLAC or AAC/M4A); on 26.20 choose a PCM16 WAV for title, ordinary gameplay or chase. Optionally apply the chase track to the spider. Sign again and accept Android’s Update to apply or restore tracks. |

The title Mod Menu, quiet start and More Visuals page are built into newly signed games, not separate packs. No Start Credits is retired in 26.20. With Better Controls installed, use the six real selectors in Pause → Controls Positioning. With TEXTURES installed, use the centered chooser left of Shop. Historical releases have not been removed.

### Rebuild either pack from source

The [Unlock All](../../1989roto/mods-src/unlock-all) and [Custom Music](../../1989roto/mods-src/custom-music) source folders need no game, music or key. Compile to new output files from the repository root:

```sh
python 1989roto/tools/compiler.py 1989roto/mods-src/unlock-all My-Unlock-All.roto
python 1989roto/tools/compiler.py 1989roto/mods-src/custom-music My-Custom-Music.roto
```

## Earlier: player 26.19

[Issued 26.19 APK and in-place update](../checks/results/mod-studio/v26.19/README.md). The [website at Pages revision #22](../checks/results/website/26.19/pages.json) advertised eight mods including No Start Credits. The two new packs and built-ins need the newer player, not 26.19. The 26.20 release did not deploy the companion website.

## Historical: using player 26.18

**Update the 1989 app you already use before importing these files.** Player 26.17 cannot read the new controls, visual or startup settings. In **⋯ → Updates → Check now**, confirm the Android **Update**. Do not uninstall 1989, clear storage or delete a library entry. [Archived 26.18 APK](https://github.com/bufferclick/1989/releases/download/1989-player-v26.18/1989.apk) · [Verified Files and online updates](../checks/results/mod-studio/v26.18/README.md).

| Individual download | What to do after import |
| --- | --- |
| [Better Controls 1.0 · Better-Controls.roto](https://github.com/bufferclick/1989/releases/download/roto-mods-26.18/Better-Controls.roto) | Open **Better Controls → Edit controls**. Save your positions, sizes and opacity, then sign again to apply them. |
| [TEXTURES 1.0 · TEXTURES.roto](https://github.com/bufferclick/1989/releases/download/roto-mods-26.18/TEXTURES.roto) | Sign with TEXTURES, then use the title button to select your own compatible rigged `.glb` for the living Granny. No model is bundled. Sign again after choosing a model or restoring the original. |
| [No Start Credits 1.1 · No-Start-Credits.roto](https://github.com/bufferclick/1989/releases/download/roto-mods-26.18/No-Start-Credits.roto) | Replaces 1.0 in place. Skips the two game credits and shows a local loading screen during startup. It does not speed up the engine. |

**Already have No Start Credits 1.0?** Keep it. Open 1989 online and tap **1 mod can be updated** (or the count shown for your library). Only eligible rows say **update available**. Check **Details** for the 1.0 → 1.1 replacement. Its position and on/off switch stay the same. An off mod stays off unless you turn it on.

**First install:** download the individual `.roto` files, then **Add mod → Choose .roto files**. You can select all three together. Do not select a ZIP, `.1989project`, GLB or catalogue JSON here. **Add mod → Download published mods** also lists compatible files for this player. Importing a mod does not change your game: **Sign Granny** with the mods you want and confirm Android’s game **Install** or **Update**.

You can keep both TEXTURES and Better Controls in the library, but **enable only one of them per sign**. When signing with TEXTURES, also turn off the menu subtitle, scoped intro and room selector. [Skin picker and supported models](../skin-studio/README.md).

## Still on player 26.17?

[No Start Credits 1.0](https://github.com/bufferclick/1989/releases/download/roto-compiler-26.15/No-Start-Credits.roto) is unchanged for players 26.14–26.17. It skips the two game-credit slides, not the Unity wordmark. [GrannyOptimized 1.0](https://github.com/bufferclick/1989/releases/download/roto-mods-26.17/GrannyOptimized.roto) works on 26.17+. See the [public catalogue](https://1989.ro.to/mods/) for other released packs.
