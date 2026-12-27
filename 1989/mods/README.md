# 1989 mod downloads

## Public: player 26.19

[Download the signed 26.19 player](https://github.com/bufferclick/1989/releases/download/1989-player-v26.19/1989.apk) · [Verified in-place update](../checks/results/mod-studio/v26.19/README.md). Keep your existing installation, library and settings; do not uninstall or clear data.

In **Add mod → Published mods**, search for a mod and choose **Details → Install**. This verifies the file into the player's private library. It doesn't write to shared Downloads or update the installed game. To use a file you already have, choose **Add mod → Choose .roto files** instead. In both cases, enable the mods you want, choose **Sign Granny**, and accept Android's game Install or Update prompt.

The issued catalogue contains **eight** mods: Fast Intro, Performance Stats, Granny Spawn Selector, GrannyOptimized, Better Controls, TEXTURES, No Start Credits and Double Saturation. [Public site and transfer checks](../checks/results/website/26.19/pages.json).

## Development only: in-game settings and two separate packs

These files need a **development player built from this branch**. They are not downloads in the live 26.19 catalogue or additions to the seven-card site draft. Try them on a spare emulator or test device; do not uninstall your public player or its signed game to try a different signer.

| File to import through Files | What to do in the signed game |
| --- | --- |
| [Custom-Music.roto](Custom-Music.roto) | **Mod Menu → Custom Music → Tracks and spider chase**. Choose a PCM16 WAV, then re-sign and accept Android's update. Title, ordinary play and chase are independent. Uncheck a track and update to restore that part. |
| [Unlock-All.roto](Unlock-All.roto) | **Mod Menu → Unlock All**. Select the local item groups, then press **Unlock missing items**. This does not spend coins or change the equipped colour; repeat use leaves owned items alone. |

Quiet startup is built into newly signed development copies, even without mods. The **draft** catalogue therefore omits standalone No Start Credits; it does not remove a pack from anyone's library or alter an already installed game. The eight issued downloads and their release history have not been changed. See the [in-game settings and device results](../game-settings/README.md), the [nine-mod sign and restore](../skin-studio/README.md) and [live controls vs. build presets](../control-studio/README.md).

To rebuild just the two pack files from the repository root (no game, WAV, account or signing key needed), use new output filenames:

```sh
python 1989roto/tools/compiler.py 1989roto/mods-src/custom-music My-Custom-Music.roto
python 1989roto/tools/compiler.py 1989roto/mods-src/unlock-all My-Unlock-All.roto
```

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
