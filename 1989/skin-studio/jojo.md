# Choosing a JoJo visual for TEXTURES

The picker reads geometry, skin weights and base colours, **not a list of approved filenames**. Granny still owns the moving skeleton, navigation and colliders. Prefer a single neutral-pose humanoid facing forward. Bent knees, crossed arms, baked poses and separate props without binding are especially hard to infer from an unrigged mesh. Auto-weighting is not the same as an artist's rig.

## Actual candidate files

These are **offline fit results for the 26.23 development reader**, not a promise that the limbs look correct on a phone. The link in each row goes to the credited artist. The test copies were read from [Slat](https://github.com/olyassrr-hue/Slat); no model is bundled. Keep the creator, original link, licence, and a description of changes with a permitted derivative. A listing’s model licence does not grant the underlying character rights.

| Model / credited creator | Tested copy | Fitted vertices / triangles |
| --- | --- | ---: |
| [Dio Brando (Part 1) — Duwangchew](https://sketchfab.com/3d-models/dio-brando-pb-part-1jjba-e44c03b6aeb749419ce15e1614e22e12) | Complete, static, one mesh | 2,747 / 5,184 |
| [Hierophant Green — Cyrone](https://sketchfab.com/3d-models/hierophant-green-d726885ed43d464a908ab98d6e4424b8) | Complete, static, one mesh; smallest fitted mesh here | 2,312 / 2,569 |
| [Jean Pierre Polnareff — Cyrone](https://sketchfab.com/3d-models/jean-pierre-polnareff-6a437dc64ee241b5ae5b77a9fb8127d4) | Complete, static, six meshes; reduced | 3,744 / 7,804 |
| [Silver Chariot — xugangruix](https://sketchfab.com/3d-models/silver-chariot-86a6bf8c3ece40818f7042dbbe5720c6) | Complete, static; reduced | 4,066 / 7,175 |

The inspected mirror copies of Jotaro Idle, Star Platinum, Kakyoin, Dio Over Heaven and The World Over Heaven were incomplete. Re-download from the original; renaming the file or changing the GLB length does not restore missing bytes. For **rigged** alternatives, [Jotaro Part 3 by KonoDioDaD](https://sketchfab.com/3d-models/jotaropart3-28ec2506857f48f2bfd3079fc0cad015) and [Star Platinum by SomeoneSae](https://sketchfab.com/3d-models/star-platinum-stardust-crusaders-jjba-05e6547e6b9046dba981b24710256de5) are promising listings, not tested copies.

## If you start with an FBX or a Mixamo download

* For a character, choose **FBX Binary → With Skin**. For a **Run** to audition on the *same Mixamo character*, choose **FBX Binary → Without Skin**, 30 FPS, **In Place** if available. Without Skin is a skeleton and motion, not a replacement body. You do not need a separate Run just to make Granny animate.
* On a computer, import the character in Blender. For a movement preview, import the motion separately and select its action on the character armature in the Action Editor. Only share an action directly if the bone names, hierarchy, rest orientation and units match. Otherwise retarget the action; changing the extension is not conversion. Check feet, shoulders, crossed limbs and clothing through the whole loop.
* For the player, export the **mesh, deform armature and clothing** from rest pose as **glTF 2.0 → GLB**, +Y up, skinning on, embedded base-colour images, no mesh compression. Leave animations off. Select the exported GLB via **Choose Granny visual**, then sign the **same game copy** and confirm Android’s **Update**. **Restore original** followed by signing restores the stock visual; no uninstall needed.
* A `.blend`, `.dae`, animation-only FBX or a downloaded Mixamo action is **not directly playable in the Android picker**. Replacing Granny's run cycle would also require a separate animation-retargeting and state-transition implementation. These tests do not claim that feature.
