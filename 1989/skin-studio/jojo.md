# Choosing a JoJo visual for TEXTURES

The picker reads geometry, skin weights and base colours, **not a list of approved filenames**. Granny still owns the moving skeleton, navigation and colliders. Prefer a single neutral-pose humanoid facing forward. Bent knees, crossed arms, baked poses and separate props without binding are especially hard to infer from an unrigged mesh. Auto-weighting is not the same as an artist's rig.

## Download the two tested GLBs

* **[Dio Brando (Part 1) (.glb)](https://raw.githubusercontent.com/olyassrr-hue/Slat/aab594be1ff484d224f1b86eb2274743ba3d9ff1/dio_brando_pb_part_1jjba.glb)** — [Duwangchew](https://sketchfab.com/3d-models/dio-brando-pb-part-1jjba-e44c03b6aeb749419ce15e1614e22e12), 710,164 bytes.
* **[Hierophant Green (.glb)](https://raw.githubusercontent.com/olyassrr-hue/Slat/aab594be1ff484d224f1b86eb2274743ba3d9ff1/hierophant_green.glb)** — [Cyrone](https://sketchfab.com/3d-models/hierophant-green-d726885ed43d464a908ab98d6e4424b8), 847,820 bytes.

These are the unchanged model files, not previews or ZIPs. Both artist listings specify CC Attribution 4.0. In a game signed with **TEXTURES**, tap **Choose Granny visual → Choose GLB in Files** and pick **one**. Return to 1989, sign the same game copy, and confirm Android’s **Update**. Choosing a file alone does not replace the installed actor.

## Actual candidate files

These are **offline fit results for the 26.23 development reader**, not a promise that the limbs look correct on a phone. The link in each row goes to the credited artist. The test copies were read from [Slat](https://github.com/olyassrr-hue/Slat); no model is bundled. Keep the creator, original link, licence, and a description of changes with a permitted derivative. A listing’s model licence does not grant the underlying character rights.

| Model / credited creator | Tested copy | Fitted vertices / triangles |
| --- | --- | ---: |
| [Dio Brando (Part 1) — Duwangchew](https://sketchfab.com/3d-models/dio-brando-pb-part-1jjba-e44c03b6aeb749419ce15e1614e22e12) | Complete, static, one mesh | 2,747 / 5,184 |
| [Hierophant Green — Cyrone](https://sketchfab.com/3d-models/hierophant-green-d726885ed43d464a908ab98d6e4424b8) | Complete, static, one mesh; smallest fitted mesh here | 2,312 / 2,569 |
| [Jean Pierre Polnareff — Cyrone](https://sketchfab.com/3d-models/jean-pierre-polnareff-6a437dc64ee241b5ae5b77a9fb8127d4) | Six static meshes; **not recommended as-is**: this copy fitted sideways in the offline preview | 3,744 / 7,804 |
| [Silver Chariot — xugangruix](https://sketchfab.com/3d-models/silver-chariot-86a6bf8c3ece40818f7042dbbe5720c6) | Complete, static; reduced | 4,066 / 7,175 |

**Installed Android evidence, separate from the offline table:** in [the 26.23 source’s Android test](https://github.com/bufferclick/1989/actions/runs/53036713283/job/164226036069), the picker, sign and Android **Update** completed for both Dio and Hierophant Green. The installed meshes had 19 influencing bones and their own colour atlas. Both the overview and upper-body cameras saw six changing silhouettes for each model. The same run also restored the original and tested TEXTURES turned off. This is a game-renderer test on an Android 14 emulator, not a guarantee that their auto-weighted knees and feet never stretch. Start with Dio or Hierophant Green rather than the sideways or truncated copies.

The inspected mirror copies of Jotaro Idle, Star Platinum, Kakyoin, Dio Over Heaven and The World Over Heaven were incomplete. Re-download from the original; renaming the file or changing the GLB length does not restore missing bytes. For **rigged** alternatives, [Jotaro Part 3 by KonoDioDaD](https://sketchfab.com/3d-models/jotaropart3-28ec2506857f48f2bfd3079fc0cad015) and [Star Platinum by SomeoneSae](https://sketchfab.com/3d-models/star-platinum-stardust-crusaders-jjba-05e6547e6b9046dba981b24710256de5) are promising listings, not tested copies.

## If you start with an FBX or a Mixamo download

* For a character, choose **FBX Binary → With Skin**. For a **Run** to audition on the *same Mixamo character*, choose **FBX Binary → Without Skin**, 30 FPS, **In Place** if available. Without Skin is a skeleton and motion, not a replacement body. You do not need a separate Run just to make Granny animate.
* On a computer, import the character in Blender. For a movement preview, import the motion separately and select its action on the character armature in the Action Editor. Only share an action directly if the bone names, hierarchy, rest orientation and units match. Otherwise retarget the action; changing the extension is not conversion. Check feet, shoulders, crossed limbs and clothing through the whole loop.
* For the player, export the **mesh, deform armature and clothing** from rest pose as **glTF 2.0 → GLB**, +Y up, skinning on, embedded base-colour images, no mesh compression. Leave animations off. Select the exported GLB via **Choose Granny visual**, then sign the **same game copy** and confirm Android’s **Update**. **Restore original** followed by signing restores the stock visual; no uninstall needed.
* A `.blend`, `.dae`, animation-only FBX or a downloaded Mixamo action is **not directly playable in the Android picker**. Replacing Granny's run cycle would also require a separate animation-retargeting and state-transition implementation. These tests do not claim that feature.

### Local conversion and motion preview

`authoring/character.py` can convert a local FBX character and sample a separate Mixamo-style run onto an existing humanoid armature. It aligns rest-space rotations before applying them, keeps the target bone lengths and mesh weights, and omits root travel. It never downloads a character or publishes an animation. For FBX install [FBX2glTF](https://github.com/facebookincubator/FBX2glTF) on your computer; GLB inputs don't require that converter. For the optional preview install NumPy and SciPy (`python -m pip install numpy scipy`).

```sh
python authoring/character.py Character.fbx Visual.glb --fbx-tool /path/to/FBX2glTF \
  --motion Run.fbx --preview Run-preview.glb
```

Choose **Visual.glb** in TEXTURES; open **Run-preview.glb** in Blender to inspect the motion. With an unrigged character omit the motion arguments, or auto-rig it first. The preview accepts baked STEP/LINEAR rotation channels on a humanoid with identifiable shoulders, hips/spine and head. It is not an IK/contact solver and does not infer a skeleton from the motion clip.

**What was exercised:** FBX2glTF 0.9.7 converted the [three.js Mixamo example](https://github.com/mrdoob/three.js/blob/dev/examples/models/fbx/mixamo.fbx) and a separate [run FBX](https://github.com/simondevyoutube/ThreeJS_Tutorial_CharacterController/blob/main/resources/zombie/run.fbx). The development mobile reader fitted the two-skin character to 4,002 vertices / 7,966 triangles. The desktop preview produced 22 animated rotation channels over a 0.667 s loop, with the character's meshes, skins and original buffer prefix unchanged. This was a Mixamo humanoid, **not** a rigged JoJo handset test. No sample FBX or converted animation is redistributed here.

### After 26.23: painted surfaces and what to re-import

These are **development changes**, not part of the public 26.23 APK. The older import could draw the back of Dio's head and the inside of his clothes even though the atlas and bones were present. The two test files declare **opaque, double-sided** materials, and their triangle winding points inward. The original game's `GrannyBakeLight12` material uses the Bakery shader with baked-light keywords, not a two-sided base-colour pass. [Earlier normal-camera result](../checks/results/working-player/post-26.23/before-painted-dio.jpg) · [source material/pass inspection](https://github.com/bufferclick/1989/actions/runs/53307873368).

The new reader uses a private, opaque, depth-writing, two-sided texture pass already compiled into the game for unrigged models whose materials **all** request opaque double-sided drawing. It multiplies the chosen atlas by white, not by Granny's baked lighting or the stock prop's grey tint. The stock material asset, game lights, animations and other characters are not overwritten. When duplications exist only for shading normals, the reader can share identical **position and UV** pairs instead of welding across the face/clothing seams. For the Part 1 Dio above this keeps **all 5,186 triangles** and **3,649 painted vertices**; Hierophant keeps 2,312 vertices / 2,569 triangles. A separate [installed Android check](https://github.com/bufferclick/1989/actions/runs/53309250540/job/165092451233) compared all 15,558 Dio and 7,707 Hierophant triangle corners with the artists’ GLBs, including the texture coordinates on both sides of a seam. Neither those counts nor six changing diagnostic silhouettes establish likeness.

**Watch the ordinary game:** [Dio at the bedroom door](../checks/results/working-player/post-26.23/dio-in-game.mp4) and [Hierophant Green crossing the doorway](../checks/results/working-player/post-26.23/hierophant-in-game.mp4). These are original excerpts from the signed nine-mod game, with its normal HUD. From about 4.2 s, Dio’s face, blond hair and costume are visible as he turns and reaches out; this is not a full-body walk. Hierophant takes several visible steps past the railing while the player holds still. The distant view does not resolve his face or individual foot contacts.

After updating to a player that includes this change, use **TEXTURES → Choose GLB in Files** to choose the artist's original GLB again, then **Return to 1989 → Sign** for the same game copy and confirm Android's **Update**. Old selections stay usable; they do not contain the UVs that an older reduction discarded. Do not uninstall the game to refresh a visual.
