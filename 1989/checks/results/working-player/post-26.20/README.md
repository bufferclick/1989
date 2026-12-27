# Post-26.20 repair checks (not a release)

**If a save appears missing, stop before signing or importing.** See the [non-destructive checks](../../../../mod-studio/README.md#if-progress-is-missing-or-unity-reports-unable-to-initialize-the-unity-engine-gfx-api). Global settings selects a game, not a shared store across different Android packages. These tests neither accessed the reported phone nor recovered its data. The [issued APK](../../mod-studio/v26.20/README.md) is still 26.20; it does not contain these repairs.

## Did an existing game keep its progress?

**Yes, in the [populated-save test on Android 14](https://github.com/bufferclick/1989/actions/runs/52164516648/job/161304931724).** The [retention step](save-retention.json) passed on `ce66956`, and an expanded check passed on `906ff6d`. A [later replay stopped at a dim title](#why-this-is-not-a-repair-release) and did **not** confirm playable progress. The successful tests used two updates, not a restore from backup:

| Stage | What the test verified |
| --- | --- |
| Public 26.20, before either update | The signed game's Shop showed **937 coins** and the unlocked Grandpa option. The old graphics menu saved **Vulkan**. |
| Update just the player | The installed game APK was byte-for-byte unchanged. The new player offered **Export**, not Import, against the old game host. |
| Confirm **Update** for the signed game | Same Android package and same local game signer. The game reached its title; the Shop still showed **937 coins** and Grandpa unlocked. The renderer menu read **Auto**. No settings document was imported to retain that progress. |
| Import a file containing *only* a new balance, on this test device | The Shop showed **852 coins**; the purchase absent from that document was **still owned**. This last check used the **new** game host. Do not try a partial import on a public 26.20 game. |

The [test](../../../../mod-studio/publish/repair_upgrade.py) started with the production 26.20 APK and used Android's same-version `-r` mechanism to install the development player on a disposable emulator. It did not reproduce a crash on the old Vulkan selection, establish the cause of any handset error, check every kind of save, or test public update discovery. There is **no repair release** in this result.

### Can the old game export without starting Unity?

**Yes, for the initialized test save.** In a [second retention step on `906ff6d`](https://github.com/bufferclick/1989/actions/runs/52166896949/job/161312633282), the **public 26.20 player and a game signed by that player** exported to a new filename after the game was stopped with Vulkan selected. The document contained the 937 balance and Grandpa ownership. Android's activity events showed the settings activity, **not** the Unity launcher. The test kept its earlier file.

Updating only the player left the game APK intact, discarded the *option to install* an obsolete staged build, and produced an identical supported-settings export from the old game. The old host was not offered Import and the unsupported reset was refused. After Android updated the same game, the fuller test repeated the Shop and cold-start checks. It also explicitly changed GLES3 back to Auto from the player without starting Unity: the supported documents before and after this reset matched, and the game's menu confirmed Auto on the next cold start. [Step receipt](export-and-reset.json) · [Shop frames and machine result](https://github.com/bufferclick/1989/actions/runs/52166896949/artifacts/18000005203). The in-player renderer reset is a **development feature**, not something the public 26.20 host can do.

### Why this is not a repair release

A [later replay on `1934d92`](https://github.com/bufferclick/1989/actions/runs/52167284659/job/161313882718) **failed after the game update**. The previous export checks completed, but the updated game never produced a normally visible title during the test. A [review of the saved frame](https://github.com/bufferclick/1989/actions/runs/52169132522/job/161319823668) showed a very dim *Granny Legacy* title with Play, Mod Menu and Quit, **not** the reported handset’s Gfx API dialog. The test did not reach the post-update Shop on that run, so it cannot establish whether that run's wallet was intact or missing. [Failure receipt](title-timeout.json). Subsequent checks retain the original startup failure and, independently, try a settings-only export on the disposable device. A successful export cannot pass the gameplay check.

## Reported character model on Android

[Skin-device run 52162995542, job 161300066176](https://github.com/bufferclick/1989/actions/runs/52162995542/job/161300066176) passed on development commit `9228632`. Android Files selected the **reported Christmas Grandpa GLB**, not a renamed triangle fixture. After signing and Android's update, the installed actor pointed to a private mesh and a private material using an embedded atlas with the red hat diffuse. In six frames of the diagnostic overview its silhouette changed by 2,138 normalized pixels; in the independent upper-body view it changed by 300. The empty geometry left zero foreground pixels in that upper-body view on all six frames. Restoring the original showed the moving Granny again. The full frames are in [`installed-skin-observations`](https://github.com/bufferclick/1989/actions/runs/52162995542/artifacts/17997404522); the [device receipt](installed-model.json) identifies the source, game digest, moving/empty controls and restoration.

The same GLB through the Kotlin reader on the JVM (ImageIO for the five embedded diffuse images) went from **5,338 vertices / 4,606 triangles** to **2,302 / 4,536**. The combined mesh referenced 19 game joints. The eyes and hat followed the head, the key and rope the neck, and the hand-held prop the right hand. This is base colour and the original game's animation, not a reproduction of all seven source animations or of its PBR lighting. No GLB or source-game image was added to the player download.

A [second Android run at `3d9d4bc`](https://github.com/bufferclick/1989/actions/runs/52165257748/job/161307332676) checked **all six parts in the installed game**, not just the input file. It found 2,302 vertices / 4,536 triangles over six distinct atlas regions, with both head attachments, both neck attachments and the right-hand prop on their intended joints. The original mesh, material and texture were unchanged. The actor moved in both views (2,405 changed silhouette pixels in the overview; 260 in the upper body). The upper-body empty control had 0–35 of 23,040 foreground pixels. [Per-part counts and device receipt](installed-six-parts.json) · [frames](https://github.com/bufferclick/1989/actions/runs/52165257748/artifacts/17998977008).

## Graphics

The [stock survey](https://github.com/bufferclick/1989/actions/runs/52161748922) read `BuildSettings.m_GraphicsAPIs = [11]` (OpenGL ES 3). Both surveyed shader banks also target GLES. A Vulkan-capable Android phone does not add Vulkan to this game build. The repair removes the obsolete override before Unity receives its arguments. The text of a Unity initialization error alone does not establish which API failed on a particular phone.

The [later menu test on `f64b9b3`](https://github.com/bufferclick/1989/actions/runs/52167066402/job/161313202341) **passed**. It read both **Rendering API: Auto** and **Rendering API: OpenGL ES 3** on the game page. After a cold restart the Unity rendering thread reported an active **OpenGL ES 3.0 SwiftShader** context on its 1440×720 draw surface. The stock FPS limit changed from **60 to 30** and survived the restart; FOV stayed at 65°. Its settings sheet stayed open across 36 advancing frame timestamps spanning 3.85 seconds. These are results for a software-rendered Android fixture, not a diagnosis of the reported phone’s GPU.

## What the menu and audio tests established

On `3d9d4bc`, the [menu job](https://github.com/bufferclick/1989/actions/runs/52165257728/job/161307332286) matched the title button, changed Stats position, colour and frame time, and observed **25 advancing Unity frame timestamps spanning 3.18 seconds** while the settings sheet stayed open. That rules out a suspended game in this sample; it isn't a handset frame-rate guarantee. The **job failed later** trying to read the selected API and limit on the More settings page, so it did not verify the cold renderer.

The [audio job](https://github.com/bufferclick/1989/actions/runs/52165257728/job/161307332133) passed. All 49 output windows matched the chosen track in each of custom title, custom bedroom and retained title. The original/restored controls did not contain the custom signals. Correlation with the game's click sound was .0234 with no tap, .9564 on Play, .9565 on Mod Menu and .9592 on Close. The in-game picker, install/update, and the local Unlock All controls worked in this run. Reading the installed chase and spider clip bindings is **not** the same as hearing them in an encounter. [Numbers and scope](menu-and-audio.json).

The [regular hunt trial](https://github.com/bufferclick/1989/actions/runs/52165257728/job/161307331947) **failed** its playback check. Music was enabled, the bedroom caption matched, and ordinary output was audible, but none of the 12 sampled blocks with Granny enabled matched the custom chase cue. This neither proves a pursuit occurred nor verifies spider playback. The [separate mixed-install job](https://github.com/bufferclick/1989/actions/runs/52166896841/job/161312633018) passed with nine packs, next-sign intro/budget changes and restoration; it checked installed bindings, not an encounter.

### 26.21 candidate: stopped game versus missing data

In [this staged update](https://github.com/bufferclick/1989/actions/runs/52189086964/job/161384275729), Android installed the game over its recognized predecessor. Unity's title remained too dim to use. [Inspection of the failed capture and settings-only export](candidate-update-stopped.json) found the same package and signer, **937 coins** and **Grandpa owned**, without reopening Unity. The foreground surface stayed at 26 frames across two samples a second apart. No post-update Shop was seen, so the release check **failed**. A dark screen and a deleted save are different findings. This doesn't diagnose a phone or certify a newer candidate.
