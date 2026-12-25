# Working Android player checks — not a release

The stable download is still [26.17](../mod-studio/v26.17/README.md). Test APKs on this branch are not an update to that download. Do not reinstall or clear a player's data to try these results.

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

**Ordinary APK check.** The same-source [build and APK index](https://github.com/bufferclick/1989/actions/runs/51855269825) completed. The [indexed APK and device record](ordinary-player-review.json) agreed: `app.buffer.n1989.player`, six ordinary visual blocks, 39 joints, `observer=false`, no bundled model, mod pack or game. The three separately built pack hashes matched the working files. The manager has the retained signer, but its 6,663,334 bytes are **not** the issued 26.17 download. Do not install or publish this review build over the public edition. The [room-import job](https://github.com/bufferclick/1989/actions/runs/51855269825/job/160326315909) **failed** its unmodified stock-title control. The signed selector played all four stops (caption matches .999/.995/.982/.989), but that cannot pass a missing control. The stock observation returned no diagnostic beyond `CalledProcessError`; we do not know what was on screen. A subsequent harness change requires the real stock title *before* signing and saves all four title scores. It retries only a sustained return to Android Home, not a wrong game frame. The [ordinary budget job](https://github.com/bufferclick/1989/actions/runs/51855269825/job/160326315930) passed: the four take rates were 2.24, 2.48, 2.46, 2.19 FPS at the matched finite 144 cap (time-weighted off 2.21, on 2.47). Those are this APK’s device-job notices, not the independent raw-recomputed comparison above. **Overall workflow: failed** because of the missing stock control; no release selection.

**Publication is separate.** These are same-source development observations, not a newer public edition or three publicly released packs. Keep the issued 1.0 No Start Credits file intact. The [offline guide](../website/expanded-handbook/README.md) also has its own verification and publication status.
