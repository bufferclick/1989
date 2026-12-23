# 1989 Mod Studio

[**Download the verified Mod Studio APK and watch the wake-up comparison**](../checks/results/mod-studio/v2/README.md).

Make a separate playable copy of **Granny: Legacy Mobile 1.3.3** with data-only mods. The original, V1 Title Builder, V1 game copy and this Studio can coexist. Do **not** uninstall V1 to install this edition.

1. Open **1989 Mod Studio**. It finds the installed original or lets you **Choose original APK**. Keep at least 1.4 GB free for staging and additional space to save/install the result.
2. **Try an included mod → Buffer's Speedrun mod**, or **Add .roto files**. There's also a **Legacy: Granny** example. A row shows which of its settings won. Tap a row for priority, enable/disable or removal.
3. **Sign Granny with 1 mod** (or the number shown) → **Save signed APK**. Open the saved document in Android Files and install it. With the example, launch **Buffer's Speedrun mod**. The app builds and verifies the signature on your device; no game APK or private key is in the download.
4. To undo the example, turn it off, sign with **0 mods**, save and install the result. Keep Studio installed: clearing its storage or uninstalling it can lose the signing key needed for future updates to those game copies. Back up saves using the game's supported options before removing a game.

“Loaded” means imported. The signing count is the number of distinct enabled packs that win one or more supported settings. Disabled or fully overridden packs do not inflate it. New imports go first. Stock cannot hot-reload these files; rebuild and install after edits. Projects can specify a separate Android ID in the reserved Studio namespace. A new ID is a new app with its own saves, not a way to update a different signer.

## Authors

Read the self-contained [AI handoff and packaging example](../../1989roto/Ai%20knowledge.readme). The [speedrun source](../../1989roto/mods-src/buffers-speedrun) and its [compiled `.roto`](app/src/main/assets/Buffers-Speedrun.roto) are both available. The speed setting changes only the three player-in-bed camera clips' timeline and tangents, not the global frame rate, AI, title/fade schedule or input code. A tenfold change to those clips is not a claim of tenfold faster loading or identical performance on all devices.

The [tested Windows x64 download](https://github.com/bufferclick/1989/actions/runs/51371309805/artifacts/17678078648) contains `roto-mod-compiler.exe`. [See the actual project form](../checks/results/mod-studio/v2/compiler.png). Open the included [Speedrun project](../../1989roto/Speedrun.1989project) alongside its `mods-src/` folder to edit the example.

The [project compiler](../../1989roto/tools/compiler.py) runs with Python 3.11+, Tk and Pillow. Its Windows standalone build needs none of those installed. **Create new project** → **Choose folder** → choose identity, an optional image, and supported effects → **Build .roto Mod File!** Save/Open project retains the local author settings without putting local paths in a mod. CLI raw-source builds remain available.

## Implementation and checks

`modstudio` is an offline Android build type (`app.buffer.n1989.modstudio`), not an in-place update to the daily manager or `titlebuilder`. The default game copy is `app.buffer.n1989.grannylegacy.modded`. `Slots` validates imports before library commit; `StudioPlan` applies the winning snapshot. Only the source's pinned identity resources, selected launcher PNGs and bounded UnityFS data regions can change, excluding signatures. Game libraries and DEX are copied unchanged. See the [device workflow](../../.github/workflows/1989-mod-studio.yml), [curve recipe generator](../wake-lab/recipe.py) and [signed clip readback](../wake-lab/read_wake.py). Read the actual run results before claiming an effect. No test submits a real account token.
