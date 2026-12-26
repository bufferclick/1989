# A56 performance presets — unchanged Windows player

**Start with Balanced 60; use Cooler 30 if heat is the priority.** These are per-game shortcuts for stock [Winlator 11.3](https://github.com/brunodev85/winlator/releases/tag/v11.3.0) on the Galaxy A56 (Xclipse 540). They launch `Granny Legacy.exe` from the original v1.0.3 release. They are **not an APK, an FPS unlock, or an A56 benchmark**. No physical-phone FPS or temperature result has been obtained here.

| Shortcut | Guest screen and requested game resolution | DXVK ceiling | Use |
|---|---:|---:|---|
| A56 - Balanced 60 | 960 × 540 | 60 FPS | First gameplay test. Budget: 16.67 ms per frame. |
| A56 - Cooler 30 | 960 × 540 | 30 FPS | Less work **if** the game can run faster than 30. Budget: 33.33 ms. |
| A56 - Clearer 60 | 1280 × 720 | 60 FPS | Compare original text clarity against Balanced on the same route. |
| A56 - Test 120 | 960 × 540 | 120 FPS | Probe only, after a comfortable, steady 60 run. Budget: 8.33 ms. |

### Use on the phone

1. Extract the **entire** `granny-legacy-rust-v1.0.3.zip` to the container's shared **D:** drive (normally Android **Download**). In Winlator's file manager confirm `D:\granny-legacy-rust-v1.0.3\Granny Legacy.exe`, with `Granny Legacy_Data` beside it. If using the verified PC copy, put that tree at the same path. Do not use `PreparedProject`, the Rust prototype or the Unity diagnostic APK.
2. Unzip the **profiles** separately in Download. Inside the Winlator container, copy the `.desktop` files from `shortcuts` on D: into **`C:\users\xuser\Desktop`**. Leave the player folder alone. Exit the container, open **Winlator → Shortcuts**, and launch **A56 - Balanced 60**. These files are for that tab, not Android's launcher. To undo, remove just these shortcuts.
3. Check that **Play opens the original difficulty screen**, text is legible, and you can start and move around the house. Black text or the wrong Play flow is a failed run, regardless of the counter. Input mapping stays in Winlator; these presets don't add controls, remove credits, change icons or patch the game.

**Manual equivalent** if your folder differs: create a normal Winlator shortcut to the real EXE. Set its screen size to **Custom 960 × 540**, Vulkan driver to **Vortek** using the system GPU driver, DX wrapper to **DXVK**, and the **DXVK framerate** to **60**. Use `-force-d3d11 -screen-width 960 -screen-height 540 -screen-fullscreen 1` as the shortcut arguments. Don't add a second driver limiter. Keep the same container and its shader caches across trials. The higher cap never lifts a lower in-game or Android limit.

### What these settings optimize

The 540p presets request **one quarter of the pixels of 1920 × 1080**. This reduces GPU work when drawing pixels is the bottleneck; it doesn't make CPU translation four times faster. DXVK translates D3D11 to Vulkan on the Xclipse GPU; these profiles don't require Qualcomm Turnip drivers. A cap can avoid rendering frames you don't need. If the game is already below the cap, raising it won't buy any speed or cooling.

A 120 Hz panel can repeat a frame; that is not 120 FPS from the game. Even a native game produces heat. Keep normal thermal protection enabled. Stop if the phone gives a heat warning or gets uncomfortably hot. No overclock, governor changes, fake frames, global Android settings or save edits are part of this kit.

### Pick the sustainable cap

Use the **house**, not a static difficulty screen. After first-launch shader/loading work, repeat the same turning and walking route for **10 minutes**, with the same game options and similar brightness, ambient conditions and charging state. Let the phone cool between comparisons. Start with 60, not unlimited. The Winlator FPS counter is a quick check; don't screen-record a timing run.

For a frame-pacing report, use Python 3.11+ and Android platform-tools (`adb`) on a PC connected to **your authorized A56**. `display_rate.py` is in the kit (in the repo: `tests/display_rate.py`). No root is needed. With the house in the foreground:

```sh
python display_rate.py --package com.winlator --list
python display_rate.py --package com.winlator --layer "PASTE EXACT GAME BUFFER LAYER" --seconds 600 --target-fps 60 --out a56-balanced.json
```

Select the active **SurfaceView/buffer for XServerDisplayActivity**, not an Activity container, overlay, task, or the home screen. Keep moving. `--target-fps` is a comparison budget; it does **not** change the phone. For a different profile, use its target FPS and a new output filename. If Android doesn't expose usable layer timestamps, the tool rejects the sample; use a Perfetto FrameTimeline capture instead of substituting the display refresh rate.

- Compare **firstMinute** to **lastMinute**, and check the whole run's p95, p99, worst interval and count over 1.5 frame budgets. A fast average can hide a frequent hitch. If Balanced fades or gets too warm, try Cooler. If 60 holds and the labels need more pixels, try Clearer. A big 720p vs 540p difference at the same cap points to graphics workload; little difference *below* the cap warrants looking at CPU/translation or driver stalls, not blindly shrinking the image further.
- Test 120 only with a display mode that allows 120 Hz and frame generation off. If the last minute falls away or is uncomfortable, keep the lower stable cap. `thermalBefore`/`thermalAfter` are Android's reported **severity**, not temperature; `null` means unavailable and `NONE` doesn't mean zero heat. This sampler reads settings/stats; it cannot stop the game or override throttling.
- The report counts **presented Winlator buffers**, not necessarily unique Windows game frames. It doesn't infer original-game FPS from panel Hz, a submission counter, interpolation or a benchmark on a different GPU. For tuning, share just the JSON and which shortcut/scene you used; no full device logs needed.

**Format references:** Winlator's [shortcut reader](https://github.com/brunodev85/winlator-app/blob/d8a1a25084afa1530e76cf2739b8aa730624b7f3/app/src/main/java/com/winlator/container/Shortcut.java), [per-game launch settings](https://github.com/brunodev85/winlator-app/blob/d8a1a25084afa1530e76cf2739b8aa730624b7f3/app/src/main/java/com/winlator/XServerDisplayActivity.java) and [DXVK cap writer](https://github.com/brunodev85/winlator-app/blob/d8a1a25084afa1530e76cf2739b8aa730624b7f3/app/src/main/java/com/winlator/contentdialog/DXVKConfigDialog.java). [Winlator's Xclipse fixes](https://github.com/brunodev85/winlator/releases/tag/v11.2.0) are a reason to test this path, not proof this game works on the A56.
