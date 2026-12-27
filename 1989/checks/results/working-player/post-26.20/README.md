# Post-26.20 repair checks (not a release)

**If a save appears missing, stop before signing or importing.** See the [non-destructive checks](../../../../mod-studio/README.md#if-progress-is-missing-or-unity-reports-unable-to-initialize-the-unity-engine-gfx-api). Global settings selects a game, not a shared store across different Android packages. These tests neither accessed the reported phone nor recovered its data. The [issued APK](../../mod-studio/v26.20/README.md) is still 26.20; it does not contain these repairs.

## Did an existing game keep its progress?

**Yes, in the [populated-save test on Android 14](https://github.com/bufferclick/1989/actions/runs/52164516648/job/161304931724).** The [retention step](save-retention.json) passed on `ce66956`. This was a test of two updates, not a restore from backup:

| Stage | What the test verified |
| --- | --- |
| Public 26.20, before either update | The signed game's Shop showed **937 coins** and the unlocked Grandpa option. The old graphics menu saved **Vulkan**. |
| Update just the player | The installed game APK was byte-for-byte unchanged. The new player offered **Export**, not Import, against the old game host. |
| Confirm **Update** for the signed game | Same Android package and same local game signer. The game reached its title; the Shop still showed **937 coins** and Grandpa unlocked. The renderer menu read **Auto**. No settings document was imported to retain that progress. |
| Import a file containing *only* a new balance, on this test device | The Shop showed **852 coins**; the purchase absent from that document was **still owned**. This last check used the **new** game host. Do not try a partial import on a public 26.20 game. |

The [test](../../../../mod-studio/publish/repair_upgrade.py) started with the production 26.20 APK and used Android's same-version `-r` mechanism to install the development player on a disposable emulator. It did not reproduce a crash on the old Vulkan selection, establish the cause of any handset error, check every kind of save, or test public update discovery. There is **no repair release** in this result.

## Reported character model on Android

[Skin-device run 52162995542, job 161300066176](https://github.com/bufferclick/1989/actions/runs/52162995542/job/161300066176) passed on development commit `9228632`. Android Files selected the **reported Christmas Grandpa GLB**, not a renamed triangle fixture. After signing and Android's update, the installed actor pointed to a private mesh and a private material using an embedded atlas with the red hat diffuse. In six frames of the diagnostic overview its silhouette changed by 2,138 normalized pixels; in the independent upper-body view it changed by 300. The empty geometry left zero foreground pixels in that upper-body view on all six frames. Restoring the original showed the moving Granny again. The full frames are in [`installed-skin-observations`](https://github.com/bufferclick/1989/actions/runs/52162995542/artifacts/17997404522); the [device receipt](installed-model.json) identifies the source, game digest, moving/empty controls and restoration.

The same GLB through the Kotlin reader on the JVM (ImageIO for the five embedded diffuse images) went from **5,338 vertices / 4,606 triangles** to **2,302 / 4,536**. The combined mesh referenced 19 game joints. The eyes and hat followed the head, the key and rope the neck, and the hand-held prop the right hand. This is base colour and the original game's animation, not a reproduction of all seven source animations or of its PBR lighting. No GLB or source-game image was added to the player download.

## Graphics

The [stock survey](https://github.com/bufferclick/1989/actions/runs/52161748922) read `BuildSettings.m_GraphicsAPIs = [11]` (OpenGL ES 3). Both surveyed shader banks also target GLES. A Vulkan-capable Android phone does not add Vulkan to this game build. The repair removes the obsolete override before Unity receives its arguments. The text of a Unity initialization error alone does not establish which API failed on a particular phone.
