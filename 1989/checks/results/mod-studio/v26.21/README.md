# Android player 26.21

[**Download 1989.apk**](https://github.com/bufferclick/1989/releases/download/1989-player-v26.21/1989.apk) · [How to update without changing game copies](../../../../mod-studio/26.21.md) · [Public release and device job IDs](delivery.json).

The public 26.20 player [discovered, downloaded and installed 26.21 with Android confirmation](https://github.com/bufferclick/1989/actions/runs/52191364807/job/161991197608). The installed APK matched the public release: `app.buffer.n1989.player`, code **26021**, **8,229,940 bytes**, SHA-256 `1bbf48168c37c26c2d76188797088aee4ee54e4062b5b372657d821dd4ece729`. The signer matches the issued 26.20 player. No game, model, song or `.roto` is bundled.

**Player update ≠ game update.** The [retained library](https://github.com/bufferclick/1989/actions/runs/52191364807/job/161412034034) kept its families, ordering and switches. The [public player-to-game replay](https://github.com/bufferclick/1989/actions/runs/52191364807/job/161991197563) found the installed game unchanged after the OTA. Signing and confirming **Update** replaced it under the same package and local signer. Its cold Shop showed **937 coins and Grandpa owned** without importing a save. The stale Vulkan choice returned to Auto. A separate [staged populated run](populated-save.json) matched 38 supported entries across the player update and observed the explicit renderer reset without changing the export. These are disposable Android results, not a recovery or diagnosis of a particular phone.

Two [earlier rehearsals](prepublication-stops.json) did not finish: [one](https://github.com/bufferclick/1989/actions/runs/52191364807/job/161413377941) stopped at the final cold title after the Shop and renderer checks; the [other](https://github.com/bufferclick/1989/actions/runs/52191364807/job/161418637476) stopped on the old, not-yet-populated 26.20 game, before any candidate install. The completed replay used the same 26.21 bytes. It does not establish that every cold launch succeeds or diagnose the handset's graphics error.

| Feature | What the running game showed |
| --- | --- |
| [Better Controls](https://github.com/bufferclick/1989/actions/runs/52191364774/job/161391619945) | All six preset faces matched the original HUD art. The moved joystick kept its position after a cold launch of the same game APK. After a build-preset update, the enlarged, relocated Pause button responded at its new location and not at its old one. |
| [Boot](https://github.com/bufferclick/1989/actions/runs/52191364751/job/161391619686) and [menus](https://github.com/bufferclick/1989/actions/runs/52191364754/job/161391619712) | Cold screen read `wait a sec :3` with and without Stats. Mod Menu, Stats, More settings and Rendering API stayed in the game window with Unity frames across the taps. The chosen FPS cap and OpenGL ES 3 selection survived restart. Not a handset performance or Vulkan claim. |
| [TEXTURES](https://github.com/bufferclick/1989/actions/runs/52191364759/job/161391619960) | Returned from Files to the player task. The reported six-part model (2,302 vertices, 4,536 triangles in the signed mesh) was fitted to the stock rig and observed in motion, with a blank control and restored actor. |
| [Custom Music](https://github.com/bufferclick/1989/actions/runs/52191364803/job/161391619876) | Android Files accepted MP3 in `.bin`, FLAC and AAC/M4A. Cancelling and a rejected replacement retained the previous title track. The title and ordinary room signatures played, restoring the room track worked, and Play, Mod Menu and Close matched the stock cue against an untapped control. Installed chase bindings are separate from witnessing an in-game pursuit; no spider playback or handset speaker measurement is certified here. |

**Tap measurements on the Android 14 software-rendered device** (not handset latency or sustained FPS):

| Tap | Screenrecord frames | Baseline median Unity frame interval | Longest Unity frame gap across tap |
| --- | ---: | ---: | ---: |
| Mod Menu | 42 | 151.4 ms | 428.4 ms |
| Stats | 39 | 105.8 ms | 218.9 ms |
| More settings | 20 | 272.2 ms | 291.1 ms |
| Rendering API | 32 | 280.4 ms | 303.0 ms |

The four tapped controls stayed in the same Activity; no whole-screen flash was detected by the recording check. With the panel held open, the test read 37 advancing Unity frame timestamps. Opening Mod Menu still had a 428.4 ms gap on this emulator; this is not a zero-stutter result. The FPS slider changed the saved **60 → 30 cap**; the stock FOV stayed at **65°**. OpenGL ES 3 was verified in a different game process after a cold launch.

**Regular chase audio:** the [four-condition trial](https://github.com/bufferclick/1989/actions/runs/52191364773/job/161391619768) heard the chosen track for **6.6 continuous seconds** of a 6.9-second recording; the Granny-off, stock and restored controls had no matches. In the [independently reviewed captures](https://github.com/bufferclick/1989/actions/runs/52372872013/job/161993340401), Granny appears at the right-hand doorway before and during the recording, then fills the view in an attack. That is evidence of playback during a visible encounter. The last frame no longer shows the movement HUD, so **the uninterrupted playable-pursuit check did not pass**. No spider encounter or physical phone speaker was tested.

[Before the cue](hunt-beforeHUD.jpg) · [During the cue](hunt-duringHUD.jpg) · [After the cue](hunt-afterHUD.jpg) · [Output counts, frame checks and hashes](hunt-cue-review.json).

[Feature receipts](new-features.json) · [Game upgrade after the production OTA](public-game-upgrade.json) · [Stable feed](latest.json). The separate Unlock All and Custom Music 1.0 downloads still require **26.20 or later**, not a new pack edition.
