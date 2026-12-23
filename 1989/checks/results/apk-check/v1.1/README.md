# 1989 Playtest Log 1.1 · see what changed on screen

[**Tested APK (Actions ZIP)**](https://github.com/bufferclick/1989/actions/runs/51318397689/artifacts/17656656718) — extract **`1989-Playtest-Log-1.1.apk`**. Android 9+. Installs as **1989 Playtest Log** beside [APK Check 1.0](../v1.0/README.md), the manager and the game. Do not uninstall or re-sign any of them.

### On your phone

1. Use the phone's **Screen record** control to record your own game screen. Select a single app if the system offers it, leave the microphone off, stop before leaving the game and trim out anything personal. The logger itself is **not** running a recording service.
2. Open **1989 Playtest Log**. **Choose APK** adds the selected build's identity and declarations. **Review a recording** opens a local MP4 (up to five minutes / 192 MiB; up to 4K). Either input can also be used alone. Files are chosen independently; the logger can't authenticate a clip as gameplay from the selected APK.
3. Use **Next change** or the time slider to review a moment. Tap the frame to enlarge it. For a useful note choose e.g. **Visible result**, type the exact label or file type shown, and tap **Add marker**. Up to 48 markers. **Undo last** removes the last note you entered, not necessarily the last time in the clip.
4. **Use timeline → Save logs.txt → Downloads → Save.** Review the text before sending **only `logs.txt`**. No video, picture or audio is attached. Save before starting a different test; choosing a replacement APK clears the previous build's timeline. This is a session tool, not a persistent recording library.

### Measured vs player-reported

- **Measured:** APK facts; clip byte count, SHA-256, MP4 duration, dimensions and rotation; up to 91 requested sample offsets. The logger compares adjacent decoded frames as 32×18 brightness grids and reports mean change plus the percentage of cells whose brightness changed by at least 24/255. A mean of at least 12 with at least 15% of cells changed flags a candidate. Longer clips get wider intervals. Limited decoding is marked **partial**.
- **Player-reported:** notes are tied to the requested clip position. A candidate is **not** a detected tap, function call, or interpretation of the image. Animation can trigger it, a small subtitle can be missed, and a decoder can return the nearest available frame. Use the actual picture to identify a visible menu.
- **Not collected:** live input, audio samples, private game state, game calls, network traffic, Android system logs, directory dumps or user accounts. The app asks for no Android permissions; it has no internet access, overlay, accessibility listener, VPN, or capture/background service. Temporary private copies are discarded after inspection/review. Only include information you want to share in your own notes.

### What worked in the device test

The [signed APK ran on Android 14](https://github.com/bufferclick/1989/actions/runs/51318397689). The test selected the stock APK and the [actual 12-second title → Options recording](../../mobile-1.3.3/play-menu/README.md) made on a separate emulator, decoded **14/14** requested frames, sought to seven seconds, entered and undid notes, and saved the combined `logs.txt` with Android Files. [Review screen](review-screen.png) · [the exported text](playtest-logs.txt). The two lines below have different sources:

```text
00:05.000 | visual change candidate | mean delta 28/255 | changed cells 38%
00:07.000 | Visible result | Options shows Visuals and Difficulty Normal
```

The first is an automatic **pixel comparison**. The second was entered in the review UI after that frame was examined; the logger didn't recognize its words. A non-video input was refused, and the static stock / declaration-only / invalid-APK controls still produced distinct results. No game was installed or launched in the **logger** test. No player's APK, recording or report was uploaded to run it.

[Device record](device.json) · [artifact digests and job IDs](provenance.json) · [source at the tested commit](https://github.com/bufferclick/1989/tree/cb4c1b393011b793a7e32967b8afeba7aeeec5a1/1989/apk-check). Package `app.buffer.n1989.playtest`, 1.1/code 2, **74,373 bytes**, SHA-256 `6f2f06a8b19dff34af50a431c8b2b026e73fbfe7fb757ff1971c52457563014a`. One-build certificate, not a manager update. Android 14 was tested; this is not a claim of an Android API 37 device run.
