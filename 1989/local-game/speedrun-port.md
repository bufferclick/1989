# Speedrun port status — Mobile 1.3.3

The [upstream project](https://github.com/T300850/GrannyLegacySpeedrunMod) documents its features, but says its implementation is private. The public v1.5.13 artifacts target the Windows MelonLoader player. They are not Android sources or `.roto` packs. A complete source port needs the implementation and permission to adapt and distribute it. No third-party DLL, media, notices or authorship information have been repackaged.

There **is** a real restart interface to target in independently authored mobile work. In the [pinned stock scene survey](https://github.com/bufferclick/1989/actions/runs/51637473142), `SettingsOpened/RestartB` only opens `AreYouSureUIRES`; the *Yes* button (`AreYouSureUIRES/QuitB`) invokes `RestartP` on `GameManager/PauseManager`. Opening the confirmation, relaunching the app, or pressing Play on a new install is not a quick restart. A `.roto` cannot choose an arbitrary Unity method. The existing scoped Fast Intro already works when the player uses this stock restart.

**Buffer's Speedrun Mod** is the requested mobile title, not the name of an already playable download. Do not rename Fast Intro as the complete port or remove existing users' working pack.

### What would count as the whole port

| Area | Mobile acceptance, not just an editor mock-up |
| --- | --- |
| Menu and language | First launch in English. The 50%-opaque circle is at top right on the actual title and pause screens. Tapping opens a centered 1989-style menu. Neither control appears over regular gameplay, including after resuming. |
| Restart and position | A small bottom-right **Restart** starts the current run over in the same game process. A hold followed by a drag must **not** restart. An unsaved move is discarded on cold launch; **Save** persists the new position there. |
| Timing and results | Start/stop on game events, record splits (including puzzles appropriate to the selected game version), compare a PB, and show/copy results. An elapsed wall clock by itself is not a run timer. |
| Seeds, spawns and practice | Apply a seed, report the seed actually used, replay a favourite, verify the chosen enemy spawns, and distinguish practice/checkpoints from timed attempts. |
| Visuals, audio and diagnostics | Verify crosshair shape/tint, post-processing and frame limits in game, test imported death audio with cooldown, and keep run validation local. A desktop input bind or codec DLL is not an Android implementation. |
| Replacement | Include the existing intro handling on first play **and** on quick restart. Check a real library update keeps order and switches before retiring standalone Fast Intro. |

The source needed for a direct port is not in the public repository. With permission to adapt and distribute it, supply a source checkout/archive and its licence or author grant; no credentials or signing keys are needed. An independently written mobile mod with similar features is a different project and should be identified as such.
