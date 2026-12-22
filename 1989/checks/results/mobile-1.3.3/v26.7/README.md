# 1989 v26.7 × Granny: Legacy Mobile 1.3.3

**The custom `.roto` file imported correctly. The stock game did not display its subtitle.** With the only mod enabled, 1989 reported `buffer.legacy-granny` as the winner for `overlay/menu/subtitle.txt`. The actual game menu showed **GRANNY** and its built-in script *legacy*, not a new **Legacy: Granny** line. Disabling the file again changed the winner back to `none`, not the menu.

[12-second off → on → off video](comparison.mp4?raw=1) · [Enabled game frame, full resolution](02-enabled-108.png) · [1989's receipt on return](02-enabled-receipt.png) · [Raw session and all three in-app compatibility reports](session.json)

| Cold launch from the signed v26.7 manager | Local winner in 1989 | What the foreground stock menu showed | Receipt when returning to 1989 |
| --- | --- | --- | --- |
| [1. Off](01-control-108.png) | `none` (0/1 enabled) | Original title and script *legacy*; no additional line | No enabled mods |
| [2. On](02-enabled-108.png) | `buffer.legacy-granny` (1/1 enabled) | Original title and script *legacy*; no additional line | Game has not declared ROTO support; no mod application confirmed |
| [3. Off again](03-disabled-108.png) | `none` (0/1 enabled) | Original title and script *legacy*; no additional line | No enabled mods |

**What was compared.** The [stock device run](https://github.com/bufferclick/1989/actions/runs/51188003375) downloaded the game and manager releases, verified their APK identities and the pinned input digests, and independently rebuilt the example from author source (`cmp` matched the release). On a clean Android 14/API 34 emulator (`x86_64,arm64-v8a` advertised), it installed only the stock game and manager, confirmed the installed game through Setup, and imported the `.roto` with Android Files. The manager's button correctly read **Open game** in all three conditions. The game process was stopped before each launch. No fixture, Lemon runtime, overlay window, edited game APK, or changes to game saves were involved.

The capture checked the foreground package at ~8, 30, 65 and 108 seconds in **each** condition, bracketing each PNG with foreground checks. The three unedited 108-second PNGs show `V1.3.3`, Shop, Achievements, Play, Quit and the original title. I also compared the enabled-run 30- and 65-second menus; neither showed the new line. The figure is animated, so differences between image hashes are expected and were **not** used as the visual verdict. The short video contains four seconds from 40 s into each original device recording at normal speed, scaled with condition labels in a separate black band. [All original recordings and frames](https://github.com/bufferclick/1989/actions/runs/51188003375/artifacts/17604020430) (CI retention: 14 days).

## Inputs and independent positive control

| Input | Identity | SHA-256 |
| --- | --- | --- |
| [Signed manager APK](https://github.com/bufferclick/1989/releases/download/v26.7/1989.26.7.apk) | `app.buffer.n1989`, 26.7/code 26007, 5,232,601 bytes, one-build preview signer | `a2f6765018dec353641996322712d4c9b7b497d424de66ab2573f9fdcde7c828` |
| [User-supplied stock release](https://github.com/bufferclick/1989/releases/tag/v1.3.3) | `com.OmegaMegaGigalIntel.GrannyLegacy`, 1.3.3/code 1, 301,250,979 bytes | `1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c` |
| [Legacy-Granny.roto](https://github.com/bufferclick/1989/releases/download/v26.7/Legacy-Granny.roto) | Schema 1, `buffer.legacy-granny` v1.0, manifest + one 14-byte text resource | `828f4d82e60c96d6617f10b2dbce904761fc91791812db885967b256d62c5c1f` |

The [session](session.json) includes both verified signing certificate fingerprints, SDKs, ABIs, per-frame checksums and the actual report text read from the manager UI. The source game filename and size match the [Mobile 1.3.3 listing documented here](../../../README.md); no independent publisher signer was supplied. Neither `app.buffer.n1989.ROTO_API` nor `app.buffer.n1989.MENU_SUBTITLE` is declared by this game. These observations apply to these bytes and device conditions, not every Unity build or every physical handset.

In the separate [build and positive-control run](https://github.com/bufferclick/1989/actions/runs/51186259607), format and seven Android instrumented tests passed. The **same signed release APK** then used Android Files and its real stack controls: the [labelled opt-in test host](https://github.com/bufferclick/1989/releases/download/v26.7/1989-test-host.png) showed `Legacy: Granny` below its title, 1989 received a post-display acknowledgement, and disabling the example removed the line. This validates the custom format and working reader path. It is **not** a stock-game render, and it did not involve LemonLoader.

[LemonLoader source review and compatibility reasoning](../../../lemonloader.md) · [Author-side Unity reader](../../../../host/unity/README.md). To get this result in an actual game build, its maintainer can wire the reader into the mobile menu scene and repeat the same off/on/off comparison under that build's own identity.
