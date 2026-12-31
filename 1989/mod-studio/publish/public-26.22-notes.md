[**Download 1989 for Android (1989.apk)**](https://github.com/bufferclick/1989/releases/download/1989-player-v26.22/1989.apk). This is the signed update to the existing 1989 player, not a game APK or a separate preview app. Android 8 (API 26) or later.

**Known issue:** a signed game can stay on the title screen after tapping **Play**, including after restoring settings or resetting the renderer. [Settings reproduction](https://github.com/bufferclick/1989/actions/runs/52980606849/job/164038571631) · [Stats update test](https://github.com/bufferclick/1989/actions/runs/52980607060/job/164038571718#step:14:1). This version was requested for public distribution with that issue; the [full automatic qualification](https://github.com/bufferclick/1989/actions/runs/52980607349) did not pass.

- With Better Controls enabled in an updated game, open **Pause → Controls Positioning**. Drag any of the six controls and adjust scale or opacity. Test is temporary; Save does not require shaking or signing again.
- The player supports signing on older Android devices. [Android 8 installer handoff and Android 11 in-place game update](https://github.com/bufferclick/1989/actions/runs/52980606955) were tested on emulators, not on every handset.
- Update your **existing** player; do not uninstall it or clear its data. Updating the player does not rebuild your game. To install new game features, sign for the same game copy and confirm Android’s **Update**. Cancel an unexpected **Install**.

`latest.json` describes this exact APK. `tested-player.json` is the original [production-player build and device record](https://github.com/bufferclick/1989/actions/runs/52980607060/job/164038571718#step:18:1); it does not certify the two failing gameplay checks above.
