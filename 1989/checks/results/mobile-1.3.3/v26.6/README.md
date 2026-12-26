# Why the example did not appear in Mobile 1.3.3

**Stock result: no additional “Legacy: Granny” line.** This time the comparison uses the released **1989 v26.6** and the user's **Mobile 1.3.3** release asset. Both a direct cold launch and a manager cold launch reached the real menu. The enabled file was the *only* file in the library. At 75 s both menus show `V1.3.3`, the **GRANNY** title and its existing script *legacy*, Shop, Achievements, Play and Quit. Neither shows the requested second line. Small differences in the animated figure are not subtitle changes.

[Direct launch frame](direct-launch.png) · [Opened from 1989, mod enabled](manager-launch.png) · [Raw observations](observations.json) · [Public interface inventory](public-interfaces.json). The PNGs are unedited landscape device captures taken with the game in the foreground; no manager or test fixture is substituting for the game.

## What we actually tried

| Diagnostic method | Observation | What it rules in or out |
| --- | --- | --- |
| 1. Identify the exact input and verify its signer | Package `com.OmegaMegaGigalIntel.GrannyLegacy`, 1.3.3/code 1; SHA-256 `1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c` | The test did not accidentally use the manager fixture, PC version or old port. Release copy, not independent publisher attestation. |
| 2. Pair via installed launcher vs original APK | Previously confirmed the installed launcher; this run selected the actual `.apk` in Android Files and paired the matching installed package/signer | The second pairing route still selected the same game. |
| 3. Recompile the example from author source | Rebuilt package and released package are byte-for-byte equivalent in content and have the same SHA-256 `828f4d82e60c96d6617f10b2dbce904761fc91791812db885967b256d62c5c1f`. The 14-byte text is exactly `Legacy: Granny` | The compiler didn't lose the colon or write the wrong path. |
| 4. Isolate priority and import via system Files | Imported the rebuilt `.roto` in a fresh manager. One file, enabled | No competing mod can win the subtitle path. |
| 5. Restart the manager | Force-stopped and reopened 1989; verified its single enabled item and unsupported-host status again | Not an ephemeral toggle lost on restart. |
| 6. Control/treatment/reversal | Earlier signed 26.5 off/on/off run: same stock menu three times, reached and sampled up to 108 s | Enabling the released mod alone did not change the title. [Video](../comparison.mp4?raw=1) |
| 7. Direct vs managed launch in 26.6 | Same game foreground at 8, 35 and 75 s in both. Compared both 75 s images | Not just a splash screen, incorrect launcher or a slow first menu. |
| 8. Check for the native ROTO reader | Neither `ROTO_API` nor `MENU_SUBTITLE` manifest declaration. 1989 reported “Launch requested. The game has not declared ROTO support; no mod application confirmed.” | 1989 did not hand a launch ID to this game or confirm an application. A receipt alone was not used for the visual verdict. |
| 9. Android **Open with** (`VIEW`) | Asked the system resolver about a `.roto` document URI as generic binary and ZIP; no matching game activity | Neither tested MIME type is a declared import route. |
| 10. Android single-file **Share** (`SEND`) | No matching game activity for either binary or ZIP | Not a single-share target. |
| 11. Android multi-file **Share** (`SEND_MULTIPLE`) | No matching game activity for either | Not a batch-share target either. |
| 12. Android Files document provider | No exported documents provider in the decoded manifest | No game-owned Files destination advertised for a user to place the mod in. |
| 13. Custom document or deep link | Independently decoded **all** exported activity filters, including `EDIT`, `GET_CONTENT`, document actions and `BROWSABLE`, not just the two queried MIME types. No advertised match | No declared external import/deep-link API found. We did not call private components. |
| 14. Android resource overlay | SDK `aapt2 dump overlayable` produced zero entries; no Android string/layout/drawable resource name containing `subtitle` | No declared Android resource-overlay target for this line. A Unity scene label is not created by renaming an Android resource. |
| 15. Shipped author examples / loose mod inputs | 11 packaged `assets/` entries, zero `.roto`, zero loose names matching the listed mod/overlay conventions | Found no shipped loose example identifying a supported input path. This name check cannot prove the absence of all possible engine features. |

These are **different diagnostic checks**, not fifteen successful patches. A previous direct-launch attempt without a verified foreground game was inconclusive and is not counted as a visual result. We did not change game saves, signatures or protections, or display an Android window on top of the game.

## Conclusion and remaining dependency

`Legacy-Granny.roto` is data. The tested manager imports and preserves it correctly. The verified game does not declare the reader the manager uses; the supported platform alternatives tested above do not connect the data to the Unity menu. A signature authenticates a build; it does not implement a reader. A differently signed APK normally cannot update the installed original.

There is now a [game-author Unity menu component](../../../../host/unity/README.md) that reads the winning text into a real scene label. Its [Android data-path check](https://github.com/bufferclick/1989/actions/runs/51129987033) passed against the released manager: read without acknowledgement, explicit confirmation and disabled fallback. That check did not run a Unity scene. The component needs to be integrated by the maintainer of the **Mobile 1.3.3 project**, or replaced with an adapter to a documented importer supplied by that maintainer. The repo has neither that mobile project nor such an importer. **No fixed stock APK or stock success capture exists in this handoff.**

Sources: [off/on/off run](https://github.com/bufferclick/1989/actions/runs/51113807639), [26.6 device diagnosis](https://github.com/bufferclick/1989/actions/runs/51127013173) and [artifact](https://github.com/bufferclick/1989/actions/runs/51127013173/artifacts/17577586146), [public interface inspection](https://github.com/bufferclick/1989/actions/runs/51129250634). The last check read only Android package metadata and public asset names. All device tests were on a disposable Android 14 emulator with ARM translation, not a physical handset.
