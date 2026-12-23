# Day-start timing in Mobile 1.3.3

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
