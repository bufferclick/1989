# 1989 · Android 26.11

[**Download 1989.apk**](https://github.com/bufferclick/1989/releases/download/1989-player-preview-v26.11/1989.apk) · [Device test](https://github.com/bufferclick/1989/actions/runs/51429061792) · [Private key setup](../../../../mod-studio/publish/PLAYER-KEY.md). Tested `app.buffer.n1989.player.preview2611` / 26011. 6,142,469 bytes; SHA-256 `31baf01b54628efca6a28470b9bdbe0d05b91720fa1fa03026247ae5d6ecdbb3`. Isolated preview. Retain older 1989 installations and the keys they hold.

| Effective identity on Home | Android install consent | Signed game opened after confirmation |
|---|---|---|
| <img src="loaded.png" alt="Home with effective icon, name and Edit" width="210"> | <img src="installer.png" alt="Android asks for installation permission" width="210"> | <img src="game-two.png" alt="Signed game with original menu and added subtitle" width="350"> |

The Android 14 run cancelled the first install, verified there was no game copy, retried, confirmed the installer and observed the **signed package come to the foreground without a test-side launch**. The player-built Fast Intro + Legacy stack kept its original animation clips, kept the global startup clock at 1, set the loaded intro to 20×, restored 1× at the HUD, and responded to the pause control. On fresh start the scene entry → control handoff took **7.57 s**; after **Pause → Restart Run → Yes**, **2.511 s** in the same process. Resuming without a restart did not re-arm or rewrite the clock. The two subsequent confirmed updates also automatically opened the intended game. Home edits applied `NightRun` / red icon with a low-gravity stack (−4.905 m/s²), then restored all stock icons, name, clock and gravity. No public game APK; stock input stayed exact. Theme, reordering, and separate Android-confirmed same-key player update 26.10 → 26.11 checked. No real user account credentials used.

[Detailed record](record.json) · [provenance](provenance.json) · [separate paired stock vs scoped clocks, both run paths](../day-start/scoped-20x.json).

[Public release and screen-recording readback](release.json). The final settled HUD was independently identified at frame 362/499 on fresh start and 114/229 on Restart, excluding the old HUD behind the pause dialog. The recorded scene timings above are not measured from the Start tap or a guessed Day 1 video frame. The public APK was downloaded without credentials and matched the tested player byte for byte.
