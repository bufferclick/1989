# Buffer's Speedrun mod in an installed, signed Granny game

**Looking for the current phone app?** [Download 1989.apk directly from Releases](https://github.com/bufferclick/1989/releases/download/1989-android-v3/1989.apk). The measurements below are for the earlier V2 preview.

[Earlier V2 Android artifact](https://github.com/bufferclick/1989/actions/runs/51373402397/artifacts/17681167102) — extract **1989-Mod-Studio.apk**. The Speedrun and Legacy subtitle packs are included in the app. [Windows project compiler](https://github.com/bufferclick/1989/actions/runs/51371309805/artifacts/17678078648) · [author handoff](../../../../../1989roto/Ai%20knowledge.readme) · [phone steps and key lifetime](../../../../mod-studio/README.md).

**The camera wakes up faster. Control does not return ten times sooner.** In the real Mobile 1.3.3 game on an API 34 emulator, the signed camera was already facing the room while the original was still turning. Both showed the joystick and responded to the settings/gear tap. The Studio did not modify the original installation.

[![Original still turning and signed copy already upright, seven seconds after the Day 1 card](day-plus-seven.png)](wake-comparison.mp4?raw=1)

[Watch the comparison, in real time](wake-comparison.mp4?raw=1) · independent captures: [original](stock-wake.mp4?raw=1) / [signed copy](fast-wake.mp4?raw=1).

| What was measured | Original | Speedrun |
| --- | ---: | ---: |
| Last key on each of the three bed-camera clips (read back from APK) | 12.4833 s | 1.2483 s |
| Day 1 card → camera matches the final room view (video) | 15.00 s | 5.20 s |
| Final view → visible joystick (video) | 1.13 s | 10.87 s |
| Day 1 card → visible joystick (video) | 16.13 s | 16.07 s |

The 10× claim applies to the **animation**, not the whole day-start sequence. The video measurements include the title and fade and are one recorded start per condition; they are not the engine's clip duration or the earliest possible accepted input. The [comparison tool](../../../../mod-studio/tools/compare_video.py) aligns the two 15 fps recordings on the first sustained Day 1 lettering against black. It detects the final view by brightness-normalized correlation against the same take's final room crop and the stick by its white centre. See [landmarks](landmarks.json). The gear opened the game's pause menu after the HUD in both cases. The software-rendered emulator's presentation intervals were noisy in both runs ([record](record.json)); this is not a phone FPS benchmark.

## What Android actually installed

The manager imported real `.roto` documents through Android Files and signed on-device. The test saved each output through Files, verified its signature, resource identities and ZIP alignment, decoded the game data independently, installed it, and matched the foreground Unity menu. No signed game or key is distributed here.

| Selection | Signing button | Verified result |
| --- | --- | --- |
| Speedrun + Legacy | **Sign Granny with 2 mods** | [Extra subtitle in game](game-two.png), faster camera, custom launcher icon and `Buffer's Speedrun mod` label |
| Speedrun only | **Sign Granny with 1 mod** | Subtitle gone, all three faster clips retained; same game ID and signer accepted as an update |
| Both off | **Sign Granny with 0 mods** | [Plain title](game-plain.png), original clip timelines and icons restored in the Studio copy |
| Actual Windows-compiled project above Speedrun; Legacy off | **Sign Granny with 1 mod** | [3 loaded, 2 enabled, 1 contributing mod](conflicts.png). `MyCoolMod.apk` installed and launched under **`app.buffer.n1989.mods.morning`** with the chosen label, icon and faster clips |

[Studio with two mods loaded](loaded.png). A repeated mod ID was refused. For each fast export the only differing entries (excluding signatures) were the two Android identity resources, six launcher PNGs and the Unity data bundle. All game libraries and DEX entries remained byte-identical. In the plain export only the two identity resources differed. All exports used the same device-local game signer; the installed original still had its pinned SHA-256. The build-time recipe changes timing/tangents on the three clips bound to `PlayerStuff/PlayerInBed/PlayerCamInBed`, not a global time scale or a per-frame script. [Full checks, clip keys/poses and APK identities](record.json).

**Login:** the [Game Jolt username/token form opened inside the signed game](login-panel.png). No credentials were entered and **successful server authentication was not tested**. The website's GitHub/Firebase sign-in is a separate system.

## Files and provenance

- [Android build + real device workflow](https://github.com/bufferclick/1989/actions/runs/51373402397); source `79263007db8fcc30ff9449dd74348ace566ccb6f`. Manager `app.buffer.n1989.modstudio`, Android 9+, **6,027,686 bytes**, SHA-256 `a4ab3a5a025cfba87627b030c1e7ebbc7da39a3b80fd91cd436ea347a6e47dfe`. [Artifact and file digests](provenance.json); [read-only check of that exact archive](https://github.com/bufferclick/1989/actions/runs/51376249396).
- [Windows x64 build + packaged EXE test](https://github.com/bufferclick/1989/actions/runs/51371309805); [actual editor](compiler.png) and [receipt](compiler-provenance.json). The standalone EXE opened and compiled the saved GUI project to the same `.roto` bytes as the build button. That exact file, SHA-256 `8a52205197d61265668a2b07bdca213ca6806df4fd381a5e43820ff9c8ba5ac8`, was imported and installed in the last Android condition above.
- [Speedrun pack](../../../../mod-studio/app/src/main/assets/Buffers-Speedrun.roto) SHA-256 `76b5e64aa0e4bcafb3eca91bc70ddaf2dda972100522081bb261e41e4a8cc337`. [Author source](../../../../../1989roto/mods-src/buffers-speedrun) and [saved editor project](../../../../../1989roto/Speedrun.1989project).
