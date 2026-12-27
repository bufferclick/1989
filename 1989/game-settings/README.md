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

**What the device checks measure.** `check_menu.py` matches the actual MOD MENU lettering before tapping it, changes the FPS cap and FOV, compares both stock Visuals captions and slider handles after Back and cold launch, and looks for Unity's graphics-device line in the new process. `check_tracks.py --playback` asks Android Files for original test WAVs from the game, checks each installed AudioClip and checks the emulator’s sound output at title and in the Day 1 bedroom. The monitor reads the disposable emulator’s mixed output, never a microphone. The short WebM stays in RAM only until the frequency check finishes; only spectrum counts are retained. Reading the hunt/spider clip is not the same as observing an actual pursuit.

The game owns the controls; the Android player keeps the private draft. The result bridge checks the calling game's local signer and reads the profile and enabled settings from that **installed** APK. Building a different copy without installing it must not redirect a running game's choices. For skin, music, intro speed and graphics budget, signing alone is not enough: accept Android's update prompt.

The [installed menu test](https://github.com/bufferclick/1989/actions/runs/52120260608/job/161163242849) matched the MOD MENU lettering and changed 60 → 30 FPS and 65° → 85° FOV on the stock Visuals page, including after restart. That run did **not** identify the active graphics backend. A saved renderer choice is not proof of a device change.

The [installed track test](https://github.com/bufferclick/1989/actions/runs/52121913710/job/161168509657) picked WAVs in Files, decoded the title, gameplay, hunt and opted-in spider clips from the updated APK, then independently restored background and spider while retaining title and normal hunt. On cold launch the local unlock reported nothing missing and the Shop still showed zero coins and an unlocked Grandpa prerequisite. The host output monitor returned silence for **stock and custom** in that run. A [later test at the emulator mixer](https://github.com/bufferclick/1989/actions/runs/52123930386/job/161174942245) did capture sound. The custom title tone was present in 49/49 windows after installation and again after restoring only the background and spider clips; it was absent from the stock title. The Day 1 bedroom was audible in both builds but the selected background tone was not identified. This confirms title playback, not ordinary gameplay or a chase.
