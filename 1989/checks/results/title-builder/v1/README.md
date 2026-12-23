# A working subtitle in a separately signed Mobile 1.3.3 game

**1989 built and signed this game copy on Android. The game itself rendered `Legacy: Granny` under the original logo and script *legacy*.** There is no window drawn over the game and no edit to the original installation. The copy also rendered `North Window` from a second pack; rebuilding without a subtitle removed just the new line.

[**Download the tested 1989 Title Builder**](https://github.com/bufferclick/1989/actions/runs/51360182561/artifacts/17675267088) (extract `1989-Title-Builder.apk`; example already inside) · [phone instructions](../../../../title-build/README.md) · [device test](https://github.com/bufferclick/1989/actions/runs/51360182561)

[![Real foreground Unity menu with Legacy: Granny below the existing title](01-subtitle.png)](01-subtitle.png)

| Captured foreground game | Result |
| --- | --- |
| [Original, before building](00-stock.png) | Built-in lettering only |
| [Signed copy, example pack](01-subtitle.png) | `Legacy: Granny` under the title; [Play still opened Options](options.png) |
| [Same copy updated, new pack](02-second.png) | `North Window` in the same slot |
| [Same copy updated, original-title mode](03-plain.png) | No extra line |
| [Original reopened alongside the copy](04-stock.png) | No extra line; installed original APK SHA-256 still matched the release |

**How to reproduce:** See [the build settings on the phone](builder.png). Use **Setup → Build signed game copy → Use Legacy-Granny.roto → Build signed APK → Save signed APK**. Install the exported APK with Android Files; open **1989: Subtitle**. Select **Use original title**, rebuild and install again to remove the line from the copy. Nothing needs to be uninstalled. Only this one menu-text slot is supported.

## What was verified

- API 34 emulator, original `com.OmegaMegaGigalIntel.GrannyLegacy`, original APK SHA-256 `1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c`. The builder used the **real 1.3.3 game**, not a cooperating fixture. The signed **builder** (`app.buffer.n1989.titlebuilder`) is 5,921,058 bytes, SHA-256 `e105d87ec8c5cbd93be352725472b7847ef26733c74162307d6c6367b5a1ac37`. This test build does not replace the regular manager.
- The manager read the winning pack and wrote a Unity scene. It used its **own Android Keystore key** and Android Files to export each APK. SDK `apksigner`, `aapt`, and `zipalign` verified the exports independently; Android installed the second and third exports as updates to the **custom** package. The test did not alter Android's package verifier. The emulator copy's certificate fingerprint is in [the run record](record.json); the user's builder generates its **own** key.
- Both source paths were exercised: an installed original for the example and a player-selected original APK document for the alternate and reset. Choosing the manager itself as the source APK was rejected. The [independent reader](../../../../title-build/tools/verify_export.py) reopened each signed export: the two text builds had their exact pack text on a sibling of `LegacyText` in `FirstPart`; the blank build had no `RotoSubtitle`. `LEGACY` remained in all three.
- Per-entry comparisons with stock found changes in `AndroidManifest.xml` and `resources.arsc` (distinct package/label) and, **only with a subtitle**, `assets/bin/Data/data.unity3d`. Signature entries are necessarily new. Game DEX, native libraries and other payload entries were unchanged. With no subtitle, the entire game data bundle matched stock.
- The unedited 1440×720 captures were taken after verifying the foreground package, original **GRANNY**, original script **legacy**, **PLAY** and **QUIT**. In the same below-title rectangle, bright letter pixels were `0, 501, 514, 0, 0` in the five states above. The different text masks overlapped by 12.0% (intersection over union). The visible words, not just a count or manager receipt, were reviewed.

[Build and frame identities](record.json) · [source commit, job IDs, artifact and file hashes](provenance.json) · [source of the builder](../../../../title-build/) · [unchanged-stock test, a different question](../../mobile-1.3.3/file-desk/README.md). Only the manager, not the game or a private key, is distributed here.
