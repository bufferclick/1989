# What the TEXTURES picker changed in the game

**Passed on the working player.** [Android 14 run 51855269888](https://github.com/bufferclick/1989/actions/runs/51855269888) opened Files from the title, rejected the invalid document, accepted both rigged GLBs and updated the installed game after each selection. The tester then selected the degenerate mesh, restored the stock Granny visual through the picker, and finally turned the pack off and signed again. The original title returned and the installed `data.unity3d` was byte-for-byte stock with the pack off. [Same-source observations](feature-review.json).

| Signed choice | Whole-body frame | Upper-body frame | Median counts: whole / upper |
| --- | :---: | :---: | ---: |
| Narrow GLB | ![Narrow GLB: full-body camera](controls-and-startup/paired/narrow-overview.jpg) | ![Narrow GLB: upper-body camera](controls-and-startup/paired/narrow-upperBody.jpg) | 886.5 / 2,665.5 |
| Wide GLB | ![Wide GLB: full-body camera](controls-and-startup/paired/wide-overview.jpg) | ![Wide GLB: upper-body camera](controls-and-startup/paired/wide-upperBody.jpg) | 1,710 / 6,278.5 |
| Empty triangles | ![Empty triangles: full-body camera](controls-and-startup/paired/empty-overview.jpg) | ![Empty triangles: upper-body camera](controls-and-startup/paired/empty-upperBody.jpg) | 364.5 / 0 |
| Restore original | ![Restore original: full-body camera](controls-and-startup/paired/restored-overview.jpg) | ![Restore original: upper-body camera](controls-and-startup/paired/restored-upperBody.jpg) | 3,356 / 12,426.5 |

The paired insets in each row came from **the same original game screenshot**. A separate [archive readback](https://github.com/bufferclick/1989/actions/runs/51857307574) reproduced all eight captured area counts before encoding these thumbnails. [Image hashes, sample counts and crop coordinates](controls-and-startup/paired/frames.json).

The last column summarizes six frames sampled over 23,040 pixels per inset. Both views recorded shape changes with each real mesh and after restoring the original. The six upper-body blank counts were **0, 0, 14, 0, 0, 27**; every one was below the predeclared 65-pixel ceiling. The overview independently retained other geometry. Its counts are for the dressed actor, not the selected mesh alone.

The installed readback compared 27,934 other original scene objects, including 2,765 physics and animation objects, without changing their bytes. This is a sign-time visual change to the **living** renderer, not a replacement for Granny’s material, rig, ragdoll or hitbox, and not a measurement of attack reach. Both cameras are test instrumentation, not part of the ordinary player.

**Compatibility:** the current sign-time TEXTURES profile cannot be signed together with Better Controls, the menu subtitle, scoped intro or room selector. Turn those off before signing with TEXTURES; the player does not disable them silently. The separate Better Controls check is not a test of that combination.

## Earlier whole-body trial: why a blank mattered

These are game captures, not previews generated from the GLBs. On a disposable Android 14 device the tester installed the TEXTURES pack, tapped [TEXTURES on the signed game's title](controls-and-startup/skin-title-control.png), selected a GLB through Android Files, signed and approved the game update, then entered the Day 1 HUD. Each switch required another sign and install. The green background belongs to a test camera on the original living actor's layer; this camera is not for distribution.

| Narrow mesh | Wide mesh | Empty triangles, same rig |
| :---: | :---: | :---: |
| ![Installed narrow articulated mesh in the whole-body view](controls-and-startup/whole-body-narrow.jpg) | ![Installed wide articulated mesh in the same view](controls-and-startup/whole-body-wide.jpg) | ![Residual geometry with the chosen mesh blank](controls-and-startup/whole-body-empty-frame.jpg) |
| 894 foreground pixels | 1,755 foreground pixels | 357 foreground pixels |

Counts are from the **entire camera inset sampled at 160 × 144**, before generating these JPEGs. The first and last captured masks differed at 365 pixels for narrow and 490 for wide. The Android check also read back the chosen vertex positions, triangle indices and joint assignments in the installed APK, not just the file name in the picker.

**Why the first run failed:** the two installed shapes are visibly different, but the empty triangles did not leave a green-only view. Residual geometry, most visibly at the lower legs, remained. Some of the whole-body pixels therefore cannot be attributed to the chosen model. The unchanged limit was 65; the blank produced 348–410 pixels. This run did **not** reach restore or disable, prove collision reach, or issue a player update.

[Android run](https://github.com/bufferclick/1989/actions/runs/51853419065) · [Selected meshes and original observation](controls-and-startup/skin-swaps-and-blank.json) · [Independent screenshot readback](https://github.com/bufferclick/1989/actions/runs/51855659105) · [Full-frame hashes, crop coordinates and thumbnail hashes](controls-and-startup/skin-first-and-last-frames.json)
