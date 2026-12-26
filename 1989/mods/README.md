# 1989 mod downloads

## Using the released player 26.18

**Update the 1989 app you already use before importing these files.** Player 26.17 cannot read the new controls, visual or startup settings. In **⋯ → Updates → Check now**, confirm the Android **Update**. Do not uninstall 1989, clear storage or delete a library entry. [Stable player APK](https://github.com/bufferclick/1989/releases/download/1989-player-v26.18/1989.apk) · [Verified Files and online updates](../checks/results/mod-studio/v26.18/README.md).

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

## Development changes (not an OTA)

In the development player use **Add mod → Mod catalogue → Install**. Search or filter by category. The button verifies the file into the private library: it does not open Files, write a shared download, or apply the mod to an installed game. An installed row can show **Update**, **In library**, **Newer version installed** or a reason it cannot be replaced. The check includes mods that are off.

The companion site build contains **17 individual files**. Thirteen are Granny effects: the seven issued catalogue packs, Double Saturation, Legacy: Granny (same subtitle, reviewed 1.0 → 1.1 adoption), Low gravity, Soft Fall, Practice menu and the original Speedrun effect as **Classic Wake**. That last edition has its own family so installing it cannot downgrade Fast Intro. An original pre-UUID Speedrun 1.0 can be matched to Fast Intro by its verified 26.9 fingerprint; replacing it still requires tapping Update. The four remaining cards are clearly marked other-host references: Field Clock, Lantern Shift and both stock HUD lab profiles. The new reference reader only stores those exact manifests; even Lantern Shift’s subtitle does not participate in Granny signing. Layout Test and Morning are CI inputs, not releases. There is no Pocket Menu card, pack or install action.

[Catalogue source](../../1989roto/web/src/collection.json) · [Cross-check all authored families](../site-care/check_collection.py) · [Complete offline author guide](../deliverables/guide/1989-guide.txt). The older release feeds and their immutable downloads have not been repurposed.

The [mixed Android check](../checks/results/working-player/controls-and-startup/mixed-layout.json) exercised TEXTURES alongside five other mods and restored stock with the same signer. [Control positions in the game vs. build presets](../control-studio/README.md) explains the change to Pause → Controls Positioning. Neither changing a website listing nor installing a mod into the library updates an already installed 26.18 game.
