# 1989 · Android 26.10

[**Download 1989.apk**](https://github.com/bufferclick/1989/releases/download/1989-player-preview-v26.10/1989.apk) · [Device test](https://github.com/bufferclick/1989/actions/runs/51414227302) · [Private key setup](../../../../mod-studio/publish/PLAYER-KEY.md). Tested `app.buffer.n1989.player.preview2610` / 26010. 6,089,158 bytes; SHA-256 `8c21786e0f1eae4de55d27bfe6056deda1f745ed6fb45756d69c890ecbc5cb3e`. Isolated preview. Retain older 1989 installations and the keys they hold.

| Effective identity on Home | Android install consent | Signed game opened after confirmation |
|---|---|---|
| <img src="loaded.png" alt="Home with effective icon, name and Edit" width="210"> | <img src="installer.png" alt="Android asks for installation permission" width="210"> | <img src="game-two.png" alt="Signed game with original menu and added subtitle" width="350"> |

The Android 14 run cancelled the first install, verified there was no game copy, retried, confirmed the installer and observed the **signed package come to the foreground without a test-side launch**. The player-built Fast Intro + Legacy stack kept its original animation clips, set the simulation clock to 4, reached HUD (7.27 s from the day card in this run), and responded to the pause control. The two subsequent confirmed updates also automatically opened the intended game. Home edits applied `NightRun` / red icon with a low-gravity stack (−4.905 m/s²), then restored all stock icons, name, clock and gravity. No public game APK; stock input stayed exact. Theme, reordering, and separate Android-confirmed same-key player update 26.9 → 26.10 checked. No real user account credentials used.

[Detailed record](record.json) · [provenance](provenance.json) · [separate paired stock-vs-clock measurement](../day-start/game-clock.json).
