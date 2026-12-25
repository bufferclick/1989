# Stock-game compatibility test

**Working Android player, separate from the stock-only tests below:** [two installed GLB visuals, blank control and restore with actual camera captures](results/working-player/skin-models.md) · [same-source controls, settings, startup and timing results](results/working-player/README.md). The public 26.17 APK has not been replaced by this build.

**If a new signature is acceptable:** [1989 Title Builder produced a working subtitle in a side-by-side game copy](results/title-builder/v1/README.md). That is a different package; the unchanged-stock results below are not reclassified.

**New: [30 distinct routes and deciding tests](mod-routes.md).** Two new installable test APKs and a [new authorable pack](../picker-lab/Lantern-Shift.roto) passed a [playable Android Files control](results/picker-lab/v1/README.md): choosing the file changed both the subtitle and the winning puzzle sequence, and disabling it restored the original. On the **actual stock Mobile 1.3.3 title** the same File Desk manager offered the winning `subtitle.txt`: [off → offered → off frames](results/mobile-1.3.3/file-desk/README.md), **0 opens, no added line**. No test reader was installed in that stock run.

**Verified stock customization:** [A and B `.roto` inputs → actual gameplay stick moves → Reset](results/mobile-1.3.3/hud-profiles/README.md), including a cold launch. The lab reads the files and applies the positions through stock UI; the game does not open the `.roto`. [15-second comparison](results/mobile-1.3.3/hud-profiles/stock-hud-comparison.mp4?raw=1).

**New stock investigation:** [the title map](results/mobile-1.3.3/title-map/README.md) identifies the separate GRANNY sprite and `LEGACY` text component, the 0–3 Chase Music slider, and the seed entry field. [Seven-second holds and the stock stick editor](results/mobile-1.3.3/held-controls/README.md) produced a real tap + shake instruction for control placement, but no file format. [Programs used](../stock-lab/README.md). The [test kit and author instructions](../picker-lab/README.md) are not a game patch.

**Regular manager: [26.8 candidate × untouched Mobile 1.3.3](results/mobile-1.3.3/v26.8/README.md).** The manager's [auto-download and Android-approved same-key update](results/manager/v26.8/README.md) worked. The separate stock **off → on → off** test still showed no extra subtitle. [Stock video](results/mobile-1.3.3/v26.8/comparison.mp4?raw=1) · [26.8 test-host subtitle on](results/manager/v26.8/1989-test-host.png) / [off](results/manager/v26.8/1989-test-host-disabled.png). The stock job pins the actual [candidate run, commit and APK digest](stock-manager.json); it does not substitute the previous public release.

### Review a recording or check your own APK

[**Playtest Log 1.1**](results/apk-check/v1.1/README.md) adds offline review of a player-selected recording, measured frame changes, and timestamped notes to the `logs.txt` export. [Actual combined export](results/apk-check/v1.1/playtest-logs.txt) · [stock Play → Options → Visuals screens](results/mobile-1.3.3/play-menu/README.md). No automatic game tracing or guaranteed mod support.

[**Standalone APK Check 1.0**](results/apk-check/v1.0/README.md): open it, choose your Granny: Legacy APK, review the findings and save `logs.txt` through Android Files. No game installation, pairing or manager update is needed. The [actual export for stock 1.3.3](results/apk-check/v1.0/stock-logs.txt) found no declared 1989 subtitle slot. It does not establish that there is no in-game import or player-created folder.

## Earlier controls

**[26.7 × untouched Mobile 1.3.3](results/mobile-1.3.3/v26.7/README.md):** the manager chose the correct local subtitle file; the stock game didn't render it. [Video](results/mobile-1.3.3/v26.7/comparison.mp4?raw=1) · [LemonLoader review](lemonloader.md).

**V26.6 follow-up:** [15 diagnostic checks and two actual stock menus](results/mobile-1.3.3/v26.6/README.md). The subtitle still did not appear. A [Unity source integration for game authors](../host/unity/README.md) is separate from that stock result.

**Tested: the example mod did not add “Legacy: Granny” to the stock 1.3.3 menu.** The [recorded comparison](results/mobile-1.3.3/comparison.mp4?raw=1) uses the game APK supplied in [release v1.3.3](https://github.com/bufferclick/1989/releases/tag/v1.3.3), the [signed 1989 v26.5 preview](https://github.com/bufferclick/1989/releases/tag/v26.5) and `Legacy-Granny.roto` v1.0. All three came from the releases; none was rebuilt, patched or re-signed. This test did not install the proof host.

| Cold launch from 1989 | Stock main menu | 1989 on return |
| --- | --- | --- |
| Mod disabled | Existing **GRANNY** and script *legacy*, no added line | No enabled mods |
| Mod enabled, only file in the library | Same title and no **Legacy: Granny** subtitle | No declared ROTO support; no application confirmed |
| Mod disabled again | Same title and no added line | No enabled mods |

The API 34 emulator ran the ARM game to its actual, animated main menu. The enabled-run frames at ~30, 65 and 108 seconds show Play, Quit and the original title; the 108-second frames from both controls show the same menu. The game’s manifest does not declare `app.buffer.n1989.ROTO_API` or `app.buffer.n1989.MENU_SUBTITLE`. The current manager checks the opt-in before offering its files. A successful import is not game integration. These findings apply to the tested APK/manager pair, not to every game or mod format.

[Game frame with the mod enabled](results/mobile-1.3.3/enabled-menu.png) · [Manager’s launch receipt](results/mobile-1.3.3/enabled-receipt.png) · [Reviewed `.txt` report](results/mobile-1.3.3/compatibility.txt) · [Machine report](results/mobile-1.3.3/session.json) · [Full CI recordings and original PNGs](https://github.com/bufferclick/1989/actions/runs/51113807639/artifacts/17571151807) (artifact retention: 14 days). The short video uses six-second excerpts starting 40 seconds into each original recording at normal speed. Its labels are outside the game image.

**Provenance.** OmGi's [game page](https://gamejolt.com/games/grannylegacy/1011593) lists **Granny: Legacy Mobile** separately from the PC packages. [Public release metadata](https://gamejolt.com/site-api/web/discover/games/overview/1011593) maps package 1100558 → release 1529546 (1.3.3) → build 2039902 → `granny-legacy-v1.3.3.apk` (301,250,979 bytes). The supplied asset matches this filename, size and Android version, as well as the SHA-256 published on its GitHub release. The report includes its verified signing certificate digest; no independent OmGi signer pin or Game Jolt checksum was available for comparison.

## Repeat the check

The [hosted capture job](https://github.com/bufferclick/1989/actions/runs/51113807639) checks the pinned APKs, pairs the game through the normal UI, imports via Android Files and samples the foreground game after each launch. It records both positive and negative observations rather than failing CI for an unsupported mod. A completed CI run by itself is not a visual verdict. Only reports and captures leave the disposable runner.

For a quick phone check use **1989 → Setup → Inspect an APK → Save .txt**. This does not change the pairing. To test: pair the installation in Setup, import `Legacy-Granny.roto`, and keep other mods off. Compare the actual game menu after a fresh launch with the mod disabled, then enabled, then disabled again. An existing title that looks similar is not the extra subtitle. Lack of a receipt is not proof of what appeared on screen. No patching, root, injected code or APK redistribution is needed.

For a reproducible recording on a disposable **ABI-compatible** device, install Android build tools (`aapt`, `apksigner`) and platform tools (`adb`) and run:

```sh
python3 1989/checks/stock-menu.py --game /path/to/original.apk --manager /path/to/1989.apk --serial DEVICE_SERIAL --output /new/local/report-folder
```

The interactive recorder fingerprints the inputs, refuses the manager/test host as the game, checks the actual foreground package, and saves control/enabled/disabled library and menu PNGs, MP4s and a local JSON record. No private game files or APKs are exported. If the game cannot start on the device, needs an account, or its menu cannot be reached, stop and record the result as inconclusive. Do not disable application protections to make the test pass. `1989/ci/preview.py` is a **different** test of the documented opt-in host contract, not this stock-game check.
