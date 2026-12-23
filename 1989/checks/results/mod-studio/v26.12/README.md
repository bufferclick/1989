# 1989 · Android 26.12

[**Download 1989.apk**](https://github.com/bufferclick/1989/releases/download/1989-player-v26.12/1989.apk) · [Device test](https://github.com/bufferclick/1989/actions/runs/51452606216) · [Private key setup](../../../../mod-studio/publish/PLAYER-KEY.md). Tested `app.buffer.n1989.player` / 26012. 6,150,796 bytes; SHA-256 `e5b0ccceca5d7b2e2a369913eff47c5602ed97bd9ad753a0782baf7c8e78fb36`. Permanent owner-key player.

| Effective identity on Home | Android install consent | Signed game opened after confirmation |
|---|---|---|
| <img src="loaded.png" alt="Home with effective icon, name and Edit" width="210"> | <img src="installer.png" alt="Android asks for installation permission" width="210"> | <img src="game-two.png" alt="Signed game with original menu and added subtitle" width="350"> |

The Android 14 run cancelled the first install, verified there was no game copy, retried, confirmed the installer and observed the **signed package come to the foreground without a test-side launch**. The player-built Fast Intro + Legacy + Performance Stats stack kept its original animation clips, kept the global startup clock at 1, set the loaded intro to 20×, restored 1× at the HUD, and responded to the pause control. On fresh start the scene entry → control handoff took **5.741 s**; after **Pause → Restart Run → Yes**, **1.95 s** in the same process. Resuming without a restart did not re-arm or rewrite the clock. The two subsequent confirmed updates also automatically opened the intended game. Home edits applied `NightRun` / red icon with a low-gravity stack (−4.905 m/s²), then restored all stock icons, name, clock and gravity. No public game APK; stock input stayed exact. Theme, reordering, and separate Android-confirmed same-key player update 26.11 → 26.12 checked. No real user account credentials used.

[Detailed record](record.json) · [provenance](provenance.json) · [separate paired stock vs scoped clocks, both run paths](../day-start/paced-20x.json).

## Meter, FOV and frame pacing

The number on the [active HUD](performance-stats.png) changed while playing. The screenshots were read on the test runner, not by the Android player. Only the optional player-owned adapter collects game-image timestamps. The `.roto` contains a Boolean request, no code.

| Where measured | Three displayed readings (FPS / mean milliseconds per delivered frame) |
|---|---|
| Title menu | 6.9 / 145.1 · 8.2 / 121.7 · 9.4 / 105.9 |
| Resumed gameplay | 2.8 / 351.3 · 1.0 / 976.4 · 0.6 / 1,626.4 |

Play, Pause, Resume and Restart responded. These are neither network ping nor input delay, and do not establish what a physical handset will render. Turning the mod off restored the stock activity and removed the display adapter from the next build.

| Before Android **Update** | After **Update**, new name and stack |
|---|---|
| [![Field of view 85f, FPS Limit 60, meter enabled](chosen-fov.png)](chosen-fov.png) | [![Field of view 85f, FPS Limit 60, meter absent](after-sign-fov.png)](after-sign-fov.png) |

The player moved the FOV knob from x=648 to **765**. The updated game still displayed **85f** at x=765; the FPS Limit knob stayed at x=1004 (**60**) in both captures. All three game installations used the same package and signing certificate. This is not a transfer of private data between different installations or signers. Keep the old player and game when moving from any of the numbered previews. Do not remove an old game to make space for an update if you want its saves.

[Matched 20× pacing comparison](../day-start/frame-pacing.json): the intro-only fixed-step budget reduces physics catch-up pressure. The software-rendered emulator still presented only six images per intro; this isn't evidence of smooth rendering on a phone.

[Public download verification](publication.json) · [Publisher and independent video check](https://github.com/bufferclick/1989/actions/runs/51455490115). The public APK and stable update record each matched the reviewed bytes.
