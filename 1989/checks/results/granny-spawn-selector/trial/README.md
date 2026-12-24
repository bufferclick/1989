# Granny Spawn Selector — Android game trial, not a downloadable mod

On a dedicated Android 14 emulator, the **Granny spawn** slider appeared below **Item Preset** in the stock Mobile 1.3.3 Options screen. Selecting a stop moved the new handle and did not move Item Preset. The test entered the game through Continue and Tips, observed Granny at the chosen position, reached the playable HUD and opened Pause at each stop.

![Stock Item Preset above the four-stop Granny spawn slider, with Bedroom selected](3-selected.jpg)

| Stop | View from Granny at spawn | Observed world position (x, y, z) |
| --- | --- | --- |
| 1 · Basement | [Barrels, drain and stairs in the basement](1-agent.jpg) | 0.64, 7.19, 0.69 |
| 2 · Living room | [Couch, armchair and television](2-agent.jpg) | −18.81, 13.42, −7.86 |
| 3 · Bedroom | [Green-walled room with a bed and a window](3-agent.jpg) | −10.25, 20.03, 0.69 |
| 4 · Middle floor | [Wooden landing and adjoining stairs](4-agent.jpg) | 2.97, 12.44, −23.42 |

The test chose **3 → 1 → 4 → 2**, not just the default. Two independent views located a marker attached to Granny’s actual navigation agent, not her requested destination. Two readings per stop were within 0.17 game units of the authored point. The three bearings in each room photo were taken in the same frame. [Device run](https://github.com/bufferclick/1989/actions/runs/51660099229) · [measurements, handle positions and image digests](observed.json) · [raw screenshot read-back](https://github.com/bufferclick/1989/actions/runs/51661444403).

**What this establishes:** the in-game control and room handoff work in the observed game copy. A separate [layout check](https://github.com/bufferclick/1989/actions/runs/51658635322) composed the selector without its observation cameras, with and without the existing title, intro, wake and world settings (16 layouts). That check did not install a player or build a release pack. Neither public 26.13 nor the [tested 26.14 player candidate](../../mod-studio/v26.14/README.md) has a selector slot. An installable release still needs the player and compiler integration and an on-device import, sign, play and disable test. Do not distribute the observed game.
