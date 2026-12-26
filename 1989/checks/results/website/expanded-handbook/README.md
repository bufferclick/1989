# Offline handbook: 62-chapter edition

[Download the tested 62-chapter TXT](https://github.com/bufferclick/1989/blob/046769d36054dae25c3e519581a2b70bb0d74108/1989/deliverables/guide/1989-guide.txt) · [Exact check results](checks.json) · [Source at the time of the recording](https://github.com/bufferclick/1989/tree/046769d36054dae25c3e519581a2b70bb0d74108)

For the later 64-chapter edition, including the 153-file source volume and its separate Android run, see [post-26.18 checks](../../working-player/post-26.18/README.md).

This historical file is 413,940 bytes, with 62 chapters and 58 pinned source listings. Its SHA-256 is `87ea394d2ccdfb6091afad04e08f6171798d1c79fbe1a1c769492f3e794c180f`. The released player contract, editable Unity project and sign-time Android development sources are separate sections; copying a listing does not add an effect to a released player.

- **Player test:** [run 51839239238](https://github.com/bufferclick/1989/actions/runs/51839239238) generated the TXT, compared it to the download above, and used only the TXT as author input. Its `Practice.roto` was imported into the unmodified public **26.14** player on Android 14. The game showed the custom menu, its `+25 gold` button changed the local Shop from 0 to 25, and the frame meter displayed changing readings. Disabling and signing again removed the menu while keeping the same game package, signer and balance. Each *new* Practice project gets its own family UUID; a rebuild of the same project retains it.
- **Offline author checks:** the same reader input recreated the Better Controls, No Start Credits 1.1 and TEXTURES packs byte-for-byte against their working examples. It also recreated 12 owner-side files and two distinct weighted GLBs. These rebuilds are not three in-game playthroughs. For working-player device results, see [the separate checks](../../working-player/controls-and-startup/).
- **Website checks:** [run 51839239261](https://github.com/bufferclick/1989/actions/runs/51839239261) passed the release build, no-JavaScript reader, returning-browser checks, first-party download verification and proposal preview. [Accounts and phone tools](https://github.com/bufferclick/1989/actions/runs/51839239298) passed against emulators. Neither run deployed Pages or Firebase. The [PR 18 receipt](../docs-reader/) describes the previous, 40-chapter live edition; it is **not** publication proof for this TXT.

**Development listing erratum:** the Android skin listing is pinned to `aee7a0d`. Its first title used artwork with “PLAY” baked in. The [corrected title author](https://github.com/bufferclick/1989/blob/90e0b2917f94e052ed12a482fadb6d5ff279aecd/1989/skin-studio/skin_recipe.py) uses the neutral frame from Shop and its own caption. [The subsequent device run](https://github.com/bufferclick/1989/actions/runs/51852034485) matched the stock title and opened Files; it did not complete a model swap. A [later installed sighting](../../working-player/controls-and-startup/skin-swaps-and-blank.json) recorded moving narrow and wide meshes but failed the empty-geometry control. The [subsequent paired observation](../../working-player/skin-models.md) passed for both choices, blank, restore and off. It tests a later working player; it is not a release or a new execution of the listings in this edition. These corrections do not change any of the three example pack payloads or the verified TXT bytes.

To repeat the offline author check from the repository root:

```sh
node 1989roto/web/handbook/export.mjs > /tmp/1989-guide.txt
cmp /tmp/1989-guide.txt 1989/deliverables/guide/1989-guide.txt
python3 1989/site-care/check_guide_only.py --guide /tmp/1989-guide.txt
```
