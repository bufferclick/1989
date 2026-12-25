# What the TEXTURES picker changed in the game

These are game captures, not previews generated from the GLBs. On a disposable Android 14 device the tester installed the TEXTURES pack, tapped [TEXTURES on the signed game's title](controls-and-startup/skin-title-control.png), selected a GLB through Android Files, signed and approved the game update, then entered the Day 1 HUD. Each switch required another sign and install. The green background belongs to a test camera on the original living actor's layer; this camera is not for distribution.

| Narrow mesh | Wide mesh | Empty triangles, same rig |
| :---: | :---: | :---: |
| ![Installed narrow articulated mesh in the whole-body view](controls-and-startup/whole-body-narrow.jpg) | ![Installed wide articulated mesh in the same view](controls-and-startup/whole-body-wide.jpg) | ![Residual geometry with the chosen mesh blank](controls-and-startup/whole-body-empty-frame.jpg) |
| 894 foreground pixels | 1,755 foreground pixels | 357 foreground pixels |

Counts are from the **entire camera inset sampled at 160 × 144**, before generating these JPEGs. The first and last captured masks differed at 365 pixels for narrow and 490 for wide. The Android check also read back the chosen vertex positions, triangle indices and joint assignments in the installed APK, not just the file name in the picker.

**Why the first run failed:** the two installed shapes are visibly different, but the empty triangles did not leave a green-only view. Residual geometry, most visibly at the lower legs, remained. Some of the whole-body pixels therefore cannot be attributed to the chosen model. The unchanged limit was 65; the blank produced 348–410 pixels. This run did **not** reach restore or disable, prove collision reach, or issue a player update.

[Android run](https://github.com/bufferclick/1989/actions/runs/51853419065) · [Selected meshes and original observation](controls-and-startup/skin-swaps-and-blank.json) · [Independent screenshot readback](https://github.com/bufferclick/1989/actions/runs/51855659105) · [Full-frame hashes, crop coordinates and thumbnail hashes](controls-and-startup/skin-first-and-last-frames.json)
