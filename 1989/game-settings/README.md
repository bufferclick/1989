# Settings in a locally signed Mobile 1.3.3 game

These are development-player features, not an update to an already installed 26.19 game. Sign the game copy and accept Android’s installer. No stock APK, game art, compiler executable or signing key belongs in a mod.

| In the game | What changes | When |
| --- | --- | --- |
| Title → **Mod Menu** (between Play and Quit) | Browse the library snapshot, including off entries. Settings belong to the winning slot, not a display name. | Every new copy, even without mods |
| Performance Stats | Position, colour, FPS, frame time, Android battery °C and thermal status. Battery is not CPU temperature; an unchanged reading is not a new measurement. | In game |
| Double Saturation | Saturation slider | In game |
| Better Controls | Immediate touch delivery; actual placement via Pause → Controls Positioning. Size/opacity are separate build presets. | Placement is saved in game |
| Fast Intro / GrannyOptimized | Normal versus fast bed intro; stock versus lower-detail render budget | On next sign/install |
| TEXTURES | Rigged GLB chosen via the centred dialog left of Shop | On next sign/install |
| [Custom Music](../mods/Custom-Music.roto) | Add or replace a 16-bit PCM WAV for title, ordinary gameplay and chase independently. Uncheck a track to use stock again. The spider checkbox extends the selected chase track to the spider. | Pick in Mod Menu; sign/install to apply |
| [Unlock All](../mods/Unlock-All.roto) | Explicitly unlock missing colours and/or local coin-shop items in **this copy**. Does not spend coins, equip colours, grant trophies or modify a cloud account. Already-owned items are left alone. | On pressing **Unlock missing items** |
| Play → Options → Visuals → **More settings** | Named FPS stops, field of view, rendering API. An FPS cap is not a promised frame rate. | Sliders in game; rendering API requested on cold start |

Audio selections are private to the global or isolated build profile. The stock AudioSources, pursuit logic and volume controls remain in charge: the signer redirects their existing clips to the selected sample banks, rather than playing an independent Android chase loop. No audio files are downloaded. Android Files grants access to the document the player picked; an invalid selection does not replace a valid one. Track changes affect the signed copy, never the original game.

Quiet startup is part of **every** newly signed copy, even with zero active mods. The two credit sprites and their holds are skipped, not the engine’s initialization. Old No Start Credits packs are archival inputs for released players, not a setting for new copies.

`check_menu.py` follows the installed title/menu and Visuals routes. `check_tracks.py` exercises the picker, unlock action and coin balance, then decodes real clip data from the installed game and checks an independent restore. Those checks are not physical-device latency, temperature or real-pursuit playback measurements.

**What the device checks measure.** `check_menu.py` matches the actual MOD MENU lettering before tapping it, changes the FPS cap and FOV, compares both stock Visuals captions and slider handles after Back and cold launch, and reads the renderer in the new process. It accepts a Unity device report or a current GLES 3 context on a Unity rendering thread, not Android’s dialog renderer or a startup flag. `check_tracks.py --playback` asks Android Files for original test WAVs from the game, checks each installed AudioClip and checks the emulator’s sound output at title and in the Day 1 bedroom. The monitor reads the disposable emulator’s mixed output, never a microphone. The short WebM stays in RAM only until the frequency check finishes; only spectrum counts are retained. Reading the hunt/spider clip is not the same as observing an actual pursuit.

The game owns the controls; the Android player keeps the private draft. The result bridge checks the calling game's local signer and reads the profile and enabled settings from that **installed** APK. Building a different copy without installing it must not redirect a running game's choices. For skin, music, intro speed and graphics budget, signing alone is not enough: accept Android's update prompt.

The [installed menu test](https://github.com/bufferclick/1989/actions/runs/52125382454/job/161179615068) matched the MOD MENU lettering, opened the installed library, and observed the stock Visuals settings change from a 60 to a 30 FPS **cap** and 65° to 85° FOV, including after restart. After choosing OpenGL ES 3, the restarted game’s `UnityMain` thread (PID 7917, TID 7943) had a current 1440×720 draw surface, EGL client version 3, reporting **OpenGL ES 3.0 SwiftShader**. The check neither created a context nor made one current. This identifies the active backend on that emulator; it does not establish a change from Auto, Vulkan support on a particular phone, or higher FPS.

The [installed track and inventory check](https://github.com/bufferclick/1989/actions/runs/52121913710/job/161168509657) picked WAVs in Files, decoded the title, gameplay, hunt and opted-in spider clips from the updated APK, then independently restored background and spider while retaining title and normal hunt. The local unlock added 50 missing colours and 12 local shop flags; on cold launch it reported nothing missing and the Shop still showed zero coins and an unlocked Grandpa prerequisite.

**Title and bedroom playback:** the [emulator mixer check](https://github.com/bufferclick/1989/actions/runs/52126925725/job/161184522539) detected the selected tone pairs at title and in the Day 1 bedroom. With background disabled and the game updated, the bedroom pair was absent and the custom title still played. Both scenes had audible stock controls. The ordinary bedroom source plays at its authored 1.3× pitch, so both notes move together. These are measurements from the running game, not just the installed banks. Neither an actual hunt nor speaker output on a phone was measured.

### Button sound: two matches, one failed positive control

The [stock scene](https://github.com/bufferclick/1989/actions/runs/52131220564/job/161198307569) connects Play, Shop and Quit to `GameManager.OnClickSound` and sets the `SoundClick` volume to 1. The output checks compare the **entire** decoded `ButtonClick` to the running game’s mixer, not to a simulated press. All three pressed controls must score at least **.65**, following the press; the untapped control must stay below **.35**.

| Signed-game output | No tap | Stock Play | Mod Menu | Close |
| --- | ---: | ---: | ---: | ---: |
| [Stock title music, 8 kHz analysis](https://github.com/bufferclick/1989/actions/runs/52126925725/job/161184522539) | .058 | .538 | .641 | .365 |
| [Known title notes, 8 kHz](https://github.com/bufferclick/1989/actions/runs/52129044994/job/161191307911) | .037 | .501 | .786 | .820 |
| [Known title notes, native 44.1 kHz](https://github.com/bufferclick/1989/actions/runs/52131220569/job/161198308673) | .023 | .443 | **.969** | **.958** |

Both new buttons matched the original sound in the last two measurements. The game's own Play action did not meet the same criterion, so the combined click check **failed**. No button, threshold or stock sound was changed to pass it. In the full-rate job, the independent music assertions passed: the custom bedroom pair lasted 49 consecutive 100 ms windows, and was absent in the audible original and restored bedrooms.

### Checking a hunt separately

`check_hunt.py` selects only the regular chase WAV and uses the separate room selector to choose Bedroom. It reads the stock Music and Granny checkboxes, starts the run normally, and records twelve short mixer measurements per condition: stock hunt data, custom data with Granny off, the **same installed game** with Granny on, and restored stock data. Only a continuous second of the authored tone pair bracketed by matched gameplay frames can qualify; none of the controls may match for half a second. This trial never invokes an enemy method or plays a sound directly. Installing the right file, starting in the same room or merely surviving the observation window does not establish a pursuit.
