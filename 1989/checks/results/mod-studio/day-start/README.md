# Day-start timing in Mobile 1.3.3

## Fast Intro v3 · 20× only during the loaded intro

[Android 14 comparison](https://github.com/bufferclick/1989/actions/runs/51429061970) · [measurements and artifact identity](scoped-20x.json) · [implementation and reproduction](../../../../intro-lab/README.md).

| Loaded gameplay scene → controls (elapsed) | Stock clock | Fast Intro v3 |
|---|---:|---:|
| Fresh run | 21.76 s | 7.83 s |
| Pause → Restart Run → Yes, same process | 18.62 s | 1.70 s |

Both conditions used the pinned game with identical non-rendering measurement witnesses; the reference never set a clock. The game’s actual scene-entry and control-group activations are the timing endpoints, not a tap before load, the bed camera, or the old joystick visible behind Pause. The new HUD and its gear responded after all four starts. A separate Pause → Resume did not re-arm the intro. On restart, an independent **8 scaled seconds during the intro** took 7.93 s stock vs 0.49 s modded; **4 scaled seconds after control returned** took 4.52 s vs 4.59 s. Events in the same frame can be batched. 20× is the configured simulation clock, not a wall-clock or FPS promise. Previous clock and camera experiments below used different endpoints and builds.

## Earlier experiments

The [stock scene read-back](https://github.com/bufferclick/1989/actions/runs/51400393172) resolves the actual `Days` and `MainMenu` component schemas. [Results](settings.json). `Days` references the player, bed animation, HUD group and day-title images. Its serialized scalars include `FadeSpeedText = 2.5`, the current day and fade state. There is **no separate wait-for-control duration among those `Days` fields**. The `MainMenu` timer is named `TimerSlendrina`, not a day-start delay. Shortening a title fade is not proof of an earlier handoff.

The Windows v1.0.3 declarations in `original-port` are a different game build, not the matching Mobile 1.3.3 day scheduler. No timer value or position was copied from them into the Android game. The [prior matched video](../v2/README.md) measured different events: the faster camera settled earlier, but the movement stick still appeared around 16 seconds after the Day 1 card. An early-control fix needs an earlier **working movement input** from the same start, without speeding up normal gameplay, changing sign-in or skipping unrelated startup work.

## Measured fade trial — not a release

In [one matched Android 14 run](https://github.com/bufferclick/1989/actions/runs/51401679078), the test copy used `FadeSpeedText = 25` instead of `2.5` and the three ×10 camera clips. No program code, global game speed, day number, player activation or HUD toggle was changed. Both copies reached a working pause control. [Exact frames and cadence](fade-trial.json).

| From visible Day 1 | Stock | Fade + camera trial |
| --- | ---: | ---: |
| Upright room view | 32.33 s | 7.67 s |
| Movement stick appears | 34.40 s | 28.07 s |
| Wait between the two | 2.07 s | **20.40 s** |

The final Tips tap to detected HUD was 71.22 vs 52.34 seconds, including variable scene loading. This run rendered slowly (median post-HUD presentation interval 481 vs 457 ms); do not compare its wall times to the earlier faster emulator as if hardware were identical. The trial **still leaves a long wait after getting upright**. It is not a tenfold day-start or control-handoff fix and is not packaged for players.

A [scoped name check on the same Android APK](https://github.com/bufferclick/1989/actions/runs/51403394995) recognized `Days`, `FadeSpeedText` and `PlayerBedAnim`. It did **not** find the PC declarations `DayPlan`, `StartWait`, `FinishBedWakeUp` or `TryFastForwardBed` in the ordinary mobile v31 identifier table. `CarFastForward` is not an authored bed control. [Exact checked names](skip-survey.json). This does not rule out differently named code. To change the full sequence without making the whole game run faster, the next input is the matching **Mobile 1.3.3 `Days` start/wake coroutine** (or its supported start-to-handoff hook) from the game project. Implement and time the wait, body animation, and release of player control together. Do not use the Windows source as if it were the Android build.

### Actual game clock (26.10; not the previous camera pack)

[Paired device run](https://github.com/bufferclick/1989/actions/runs/51412774157) · [measured landmarks, artifact digest and named settings](game-clock.json). One stock Mobile 1.3.3 input; both copies retained all three original bed-camera clips. The isolated signed copy had **TimeManager.m_TimeScale = 4** instead of 1. On the same Android 14 emulator:

| Wall-clock interval | Stock | Clock ×4 |
|---|---:|---:|
| Final Start tap on Tips → matched HUD | 41.67 s | 19.74 s |
| Day 1 card → upright room | 17.60 s | 6.47 s |
| Upright → visible joystick | 2.00 s | 0.40 s |
| Day 1 card → visible joystick | **19.60 s** | **6.87 s** |

A tap on the gear reached the matched in-game pause/options screen in both runs. This is a change to the game's starting simulation clock, **not** a change to FPS, IO speed, or three camera curves. It does not implement a return to 1× when the player gets up, or stop the game from changing its own time scale later. Times include emulator scheduling and are not phone performance guarantees.
