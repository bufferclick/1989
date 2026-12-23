# 1989 for Android

[**Download 1989.apk**](https://github.com/bufferclick/1989/releases/download/1989-android-v3/1989.apk) · [GitHub Release](https://github.com/bufferclick/1989/releases/tag/1989-android-v3) · [See the phone screen](../checks/results/mod-studio/v3/README.md)

Use the APK on an Android 9+ phone to make a **separate** playable copy of **Granny: Legacy Mobile 1.3.3**. The original game is not in the download. No ZIP, computer, root or account is needed. Allow at least 1.4 GB of free space for signing, plus room to save and install the copy.

1. Install and open **1989**. If the original game is installed, 1989 finds it. Otherwise tap **Choose original APK** and select your original Mobile 1.3.3 file.
2. Tap **Add mod**. Pick **Buffer's Speedrun mod** to try the included faster wake-up, or **Choose .roto files** to use your own. The header shows how many mods are loaded.
3. Tap **Sign Granny with 1 mod** (or the count shown). When it changes to **Save signed APK**, tap it and choose a folder. Open the **saved game APK** in Android Files to install it. For the speedrun example, launch **Buffer's Speedrun mod**, not the original game.

The signing count includes only mods that contribute a setting. If two set the same thing, the higher mod wins. Tap a mod to turn it off, move it first or inspect its settings. Sign and install again after a change. To restore the original settings in your separate game copy, turn off all mods and confirm **Sign plain copy**. To change the original APK, use **⋯ → Game file**.

**Already using an earlier 1989 app?** Keep it and its data. This release installs beside V1, the V2 Mod Studio preview and the daily manager; it does not migrate their libraries or keys. Add your `.roto` documents again in the new app. If an installed game copy belongs to another signer, **Make separate copy** uses a new ID and new saves, or **Cancel** leaves everything alone. For updates to your existing game with its existing saves, use the 1989 installation that signed it. Don't uninstall any manager or clear its data to force an update. This APK is a fixed preview, not a promise of in-place manager updates.

## Making a mod (optional)

The Windows compiler **makes `.roto` files**; the phone **signs the game APK**. [Windows x64 compiler](https://github.com/bufferclick/1989/actions/runs/51371309805/artifacts/17678078648) · [project form](../checks/results/mod-studio/v2/compiler.png) · [authoring guide and runnable example](../../1989roto/Ai%20knowledge.readme). Edit the [Speedrun project](../../1989roto/Speedrun.1989project) alongside its [source](../../1989roto/mods-src/buffers-speedrun), or use **Create new project → Build .roto Mod File!** The [compiled Speedrun pack](app/src/main/assets/Buffers-Speedrun.roto) is already included on the phone.

## Scope and checks

`modstudio` is the internal build-type name. This edition is `app.buffer.n1989.signed`. It signs and verifies locally; it does not download, silently install or overwrite the original game. The default game copy is `app.buffer.n1989.grannylegacy.modded`. The chosen pack can supply an ID under `app.buffer.n1989.mods`. `Slots` validates imports; `StudioPlan` applies the winning settings. Game libraries and DEX are copied unchanged. [Android flow and game-copy tests](../../.github/workflows/1989-mod-studio.yml).

[Earlier V2 game comparison and recordings](../checks/results/mod-studio/v2/README.md): the speedrun setting changes the three player-in-bed camera clips, not the game's global speed, loading time or input schedule. `START-HERE.txt` and `make_kit.py` describe that earlier, separately verified kit, not the current Release APK.
