# GrannyOptimized · mobile profile

A separate `GrannyOptimized.roto` for the 26.17 player, not an APK, FPS unlocker, global clock change or thermal override. Its only gameplay payload is `overlay/graphics/render-budget.json` with `{"profile":"mobile"}`. On older players the slot is unsupported. The GO icon is library art, not the game's launcher icon. The [Windows editor check](../checks/results/mobile-settings/26.17/windows-project.json) built the editable project with the real portable EXE and compared its manifest, GO art and mobile profile to the reference. This did not publish a new Windows compiler.

The player derives its profile from the exact 1.3.3 engine settings. Fixed DPI requests a 240-DPI rendering target on high-density displays. Each quality tier retains its existing selection, with at least one mip level of texture reduction, LOD bias capped at 0.5, no vegetation soft blending or LOD cross-fades, and at most 16 particle collision raycasts. Less texture detail and earlier geometry transitions are deliberate tradeoffs. The host asks Android for unbuffered delivery during touch gestures; the game still handles each event once. There is no busy polling, frame generation, raised clock, forced screen refresh rate, changed wallet, permission or thermal-service change. Re-sign with GO off to restore stock graphics; don't clear saves.

## What the benchmark measures

One API 34 AVD, the same signed player, same game/signer, Performance Stats 1.2 throughout. **A1 → B1 → B2 → A2**: baseline, optimized, second cold optimized launch, baseline restored. Enter the Day 1 HUD each time. Select the highest observed stock limit and read the actual label in Visuals. Fixed warm-up and a 24 s capture without screen recording or OCR during that window. Only the benchmark opts into `log.tag.RotoBench=DEBUG` on the AVD; the timestamps come from the same texture and producer as the displayed Stats numbers. Calculate FPS as intervals divided by elapsed time, and p95 from individual intervals including stalls. Save all four series, visible meter readings and cap captures. No refresh-rate counter masquerading as FPS.

For the 26.19 check, all four takes explicitly turn off **Granny** in stock Options and reread the checkbox before Continue. Earlier attempts captured a hit or blackout before the first Pause tap. Disabling the opponent in the test keeps the idle player on the Day 1 HUD; these results should not be pooled with the earlier enemy-enabled runs. No shipped game setting is changed.

Three taps per condition open the actual Pause screen, then resume. The reported time from adb tap request to **observed** Pause includes transport, screen capture and matching delay: an upper bound, not touch-to-photon latency. A software-rendered emulator cannot measure a handset's temperature, power draw, thermal throttling or physical touch and display latency. Compare both profiles at the same verified cap. Stock Mobile 1.3.3 offers no independently verified uncapped setting. For daily play on a hot phone, use a comfortable cap and stop to let it cool if Android shows a thermal warning. A higher uncapped frame rate is not evidence of lower sustained power.

In the [development player with built-in quiet startup](https://github.com/bufferclick/1989/actions/runs/52123930339/job/161174942219), the installed settings matched the expected budget on enable and returned to the baseline on disable. That baseline was derived from the original game and the built-in startup change, not copied from the first take. Both profiles used **FPS Limit (144)**. Off/on/cold-on/restored measured **2.31 / 2.51 / 2.59 / 2.38 FPS**; the two off takes together delivered 115 intervals in 49.017 s (2.35 FPS), versus 121 in 47.403 s (2.55 FPS) with the budget on. Median time to observe Pause was longer on both optimized takes. These are emulator measurements, not a handset speed or heat claim.

The [ordinary candidate player](https://github.com/bufferclick/1989/actions/runs/52125382501/job/161190293818) repeated the four takes at **2.88 / 3.14 / 3.19 / 2.85 FPS**, also at the verified 144 cap and with the installed baseline restored. Its [separate four-room check](../checks/results/granny-spawn-selector/README.md#development-player-with-the-built-in-mod-menu) passed in the same workflow. Neither job exercised the published 26.19 APK.

### Stock FPS limit: observed, not guessed

The [six Android captures](../checks/results/mobile-1.3.3/frame-limits/captions.json) from [the stock control run](https://github.com/bufferclick/1989/actions/runs/51810586409) read **V-Sync, 30, 60, 90, 120, 144**. The benchmark selects **144** (not uncapped) and checks both the caption value against those captures and the handle position on each launch. It stops if either is unreadable. V-Sync is not a substitute for an uncapped setting. An actual no-limit comparison requires a different, independently verified game build or supported game setting.

To independently recompute a finished comparison, extract its measurements artifact and run `python 1989/optimization-lab/report.py /path/to/extracted/artifact`. The script requires all four raw timestamp files, checks their summaries against `benchmark.json`, then reports per-take frame times and elapsed-time-weighted FPS. It refuses mismatched limits and incomplete restores.

### Selected public player vs. rehearsal

The [public 26.17 player](../checks/results/mod-studio/v26.17/README.md) has a separate [four-take comparison](../checks/results/mod-studio/v26.17/frames.md). Across matched windows it delivered 2.13 FPS off and 2.25 FPS on (+5.4%) on its software-rendered emulator; median time to observed Pause did not improve. Reproduce that table with `python 1989/optimization-lab/report.py 1989/checks/results/mod-studio/v26.17/render-budget.json`. Do not combine those frames with the earlier test below.

[Later working-player check with the thermal label visible](../checks/results/working-player/README.md#render-comparison-after-moving-the-thermal-label-clear-of-continue): both stock Options regions stayed readable in all four takes. The emulator delivered 2.60 FPS off and 2.80 on; both on runs were slower to show Pause. That test used a non-shipping host, not the released APK.

### Rehearsal on Android 14 (test player, not a handset)

[Device run](https://github.com/bufferclick/1989/actions/runs/51812203622) · [Measurements, pack identity and archive digest](../checks/results/mobile-settings/26.17/render-budget.json). The metric is the rate at which the signed game delivered frames. In all four takes the menu showed **FPS Limit (144)**; 144 is the configured ceiling, not the observed throughput.

| Day 1 take | GO | Measured FPS | Median frame | p95 frame | Median tap → observed Pause |
|---|---|---:|---:|---:|---:|
| A1 | Off | 2.66 | 374.62 ms | 398.44 ms | 3078.7 ms |
| B1 | On | 2.86 | 348.53 ms | 372.32 ms | 3229.0 ms |
| B2 | On, cold relaunch | 2.95 | 339.65 ms | 358.58 ms | 3204.3 ms |
| A2 | Off, stock settings restored | 2.70 | 371.67 ms | 388.12 ms | 3067.3 ms |

Across the two off windows: 124 intervals in 46.291 seconds (**2.68 FPS**). Across the two on windows: 136 in 46.841 seconds (**2.90 FPS, +8.4%**). Both on runs had shorter median and p95 intervals. All measured intervals still exceeded 33.3 ms; the extremely low absolute rates are from software rendering, not predicted handset FPS. Pause detection was **slower**, not faster, in both on runs. This experiment supports a rendering improvement on this emulator, **not** a claim of less input lag or heat on a phone. It does not qualify a player APK for release.

[Independent raw-archive check](https://github.com/bufferclick/1989/actions/runs/51814965191) · [All 264 frame timestamps](../checks/results/mobile-settings/26.17/frame-series.json). Recompute the table offline with standard Python, even after the Actions screenshot archive expires:

```sh
python 1989/optimization-lab/report.py 1989/checks/results/mobile-settings/26.17/render-budget.json
```

For a phone-specific comparison, see [the local handset trial](PHONE.md). It keeps the real frame data, available battery/thermal readings and cap declaration for each take; physical response needs a separate visual measurement. No handset improvement is assumed from the emulator results.
