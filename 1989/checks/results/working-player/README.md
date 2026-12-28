# Working Android player checks — not a release

[Post-26.20 repair checks](post-26.20/README.md): an existing 26.20 game's **937 coins and Grandpa purchase survived both in-place updates** on a disposable device. A later replay timed out at the updated game title; this is not a general recovery guarantee. A separate Android test displayed the reported Christmas Grandpa model on the moving actor. These are development observations, not an update to download.

[Development checks after 26.19](post-26.19/README.md) cover the in-game menu, music output, held controls, mixed installs, four playable stops and the catalogue draft. The measurements below are historical, not downloadable APKs. For the current public APK and in-place update, use the [issued 26.21 player](../mod-studio/v26.21/README.md). The [26.18 release and import checks](../mod-studio/v26.18/README.md) cover the three packs issued with that earlier player. Keep your existing installation and its data.

[Post-26.18 device and guide checks](post-26.18/README.md) distinguish the live game-owned position, the separate build preset, mixed TEXTURES sign, private catalogue rehearsal and the Pages review plan.

## Same-source integration check

[All four device observations](feature-review.json) were gathered on development commit [`606e89e`](https://github.com/bufferclick/1989/commit/606e89e7c4242b6a44d184815506e8ded3146f2d). Each check signed and installed an actual game; none of the disposable player APKs is a download for users.

| What was tested | What the device showed |
| --- | --- |
| [TEXTURES](skin-models.md) | Two GLBs chosen through Android Files produced distinguishable, moving visuals on the living renderer. In the separate upper-body camera the empty geometry left at most 27 of 23,040 pixels. Restoring the original and disabling the pack both passed. |
| [Better Controls](https://github.com/bufferclick/1989/actions/runs/51855269831) | Pause moved from (63,60) to (1070,455) at 163% scale and 70% opacity. The original hit no longer opened Pause; the enlarged hit did. The profile survived a cold launch and a Files round trip. Turning the mod off restored the stock editor. |
| [Global settings](https://github.com/bufferclick/1989/actions/runs/51855269843) | After the stick and slider were deliberately changed, import restored the stick to (414,462) and the sensitivity thumb from x=464 to x=566. All 42 exported options matched after a cold launch, including `Preset`. A document with an unknown key was refused. This is not a complete save backup. |
| [Startup](https://github.com/bufferclick/1989/actions/runs/51855269836) | With the 1.0 → 1.1 pack update, cold-launch sampling at 6 Hz found 9 stock wordmark matches, 0/62 with the mod and Stats, 11/86 with the mod off, and 0/61 with the mod alone. Seconds to a matched title: 18.698, 9.414, 13.319 and 9.170, respectively. This measures presentation, not disabling Unity or speeding the engine up 50×. Simulated battery readings changed from 31.6 to 35.7 °C, not CPU temperatures. |

### Render comparison after moving the thermal label clear of Continue

[Android run and raw timing archive](https://github.com/bufferclick/1989/actions/runs/51855269837) · [Report checked against the four timestamp series](performance-review.json). Performance Stats was on for every take. The original Continue and Options heading checks passed and the configured caption read **FPS Limit (144)** each time, not uncapped.

| Day 1 take | GO | Delivered FPS | p95 frame (ms) | Median tap → observed Pause (ms) |
| --- | --- | ---: | ---: | ---: |
| A1 | Off | 2.55 | 424.07 | 3,067.6 |
| B1 | On | 2.78 | 393.90 | 3,273.9 |
| B2 | On, cold launch | 2.81 | 386.57 | 3,362.2 |
| A2 | Off, restored | 2.65 | 400.31 | 3,056.7 |

Across both windows the time-weighted rate was **2.60 FPS off → 2.80 on (+7.5%)** on the software-rendered emulator. Every measured interval exceeded 33.3 ms. Both on runs took longer to observe Pause than either off run. ADB and screenshot matching are included in that timing; it is not physical touch latency. No handset cooling or ≤1 ms response result was obtained. [Earlier overlap and fix](controls-and-startup/budget-options-clear.json) · [Issued 26.17 player results, a different test](../mod-studio/v26.17/frames.md).

## Ordinary Android player: three jobs passed, one failed

[Run 51855269825](https://github.com/bufferclick/1989/actions/runs/51855269825) tested the ordinary APK from the same `606e89e` source. **The workflow failed**: the separate-room test did not match a title on the *unmodified* game. [Indexed APK, device record, failure and timing results](ordinary-player-review.json).

| Job | Result | What it established |
| --- | --- | --- |
| Build and APK review (two jobs) | Passed | The indexed 6,663,334-byte `app.buffer.n1989.player` matched its record, retained the signer and kept the moved stick after signing. Its visual recipe had six changed blocks, 39 joints and `observer=false`. No model, mod pack or game was bundled; the three separate pack hashes matched the working files. |
| [Separate room import](https://github.com/bufferclick/1989/actions/runs/51855269825/job/160326315909) | **Failed** | The signed game played all four stops (caption matches .999/.995/.982/.989). The stock game, used as the control, never produced a matched title. Its diagnostic returned only `CalledProcessError`, so the cause is unknown. The signed game cannot substitute for the missing control. |
| [Ordinary render comparison](https://github.com/bufferclick/1989/actions/runs/51855269825/job/160326315930) | Passed | Off/on/cold-on/restored: 2.24/2.48/2.46/2.19 FPS, each at the verified finite 144 cap. Time-weighted: **2.21 FPS off → 2.47 on (+11.6%)** on the software emulator; neither on take showed Pause faster. These job results are separate from the raw-timestamp comparison above. |

The [follow-up test at `9cccf06`](https://github.com/bufferclick/1989/actions/runs/51859761869) requires the matched stock title **before** signing and records its four lettering scores and screenshot digest. It retries only a sustained return to Android Home, not a wrong game frame. It cannot change the result of run 51855269825.

The indexed APK is **not the issued 26.17 download**. Do not install or publish it over the public edition.

**Publication is separate.** These are same-source development observations, not a newer public edition or three publicly released packs. Keep the issued 1.0 No Start Credits file intact. The [offline guide](../website/expanded-handbook/README.md) also has its own verification and publication status.
