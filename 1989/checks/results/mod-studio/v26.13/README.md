# 1989 · Android 26.13 device review

[Android 14 device run](https://github.com/bufferclick/1989/actions/runs/51618635681) · [paired intro timings](clocks.json) · [full record](record.json) · [artifact and file digests](provenance.json).

The exact `1989.apk` in the linked device run is `app.buffer.n1989.player` / 26013, 6,183,564 bytes, SHA-256 `fd5b7bb7d888b1b2048392317651174bffdaa2a8b840d84e32ee1fcccfdb3adc`. It has the same signer as 26.12. No original game or player signing key is included. Android confirmed each game install/update; the manager opened the intended copy. Stock remained separately installed and unchanged.

| Global game | What the test observed |
|---|---|
| [Shop award](shop-awarded.png) | Dragged Mods from [1228, 403] to [910, 371], tapped +1000 gold once. The game's own Shop went from 0 to 1000. |
| [Purchase](shop-purchased.png) | Buying the five-coin Grandpa Option removed the prerequisite and left 995. The [plain re-sign](shop-restored.png) kept the balance and unlock. |
| [Isolated sign](shop-isolated.png) | Global settings off: separate package, empty wallet. Switching back to [the global game](shop-global-again.png) showed the original 995 and unlock. |
| [Before](layout-original.png) → [moved](layout-moved.png) → [cold launch](layout-saved.png) → [re-sign](layout-restored.png) | Visible movement-stick centers: [209, 522] → [414, 462] → [414, 462] → [209, 522] px (independent full-resolution disk measurement). A cold launch is not a new sign. |
| [Chosen FOV](chosen-fov.png) · [after re-sign](after-sign-fov.png) | FOV knob moved from x=648 to 765; after update x=765. Both captures show **85f** and the unchanged FPS Limit of **60**. |
| [Original colour](shop-off.png) · [double](shop-saturated.png) · [restored](shop-restored.png) | 2580 stable chromatic Shop samples. Median error 0.625 against predicted 2× versus 39.0 against unchanged. Median off/off difference 0.0. |
| [Performance Stats](performance-stats.png) | Bottom-left, whole FPS and decimal milliseconds per delivered game frame. The display changed from **2 FPS · 446.3 ms** to **1 FPS · 842.0 ms**, then **1 FPS · 1091.8 ms**. Not network latency or a promise about physical-phone FPS. |

The Android package updater was also exercised with **isolated, same-key 26.12 → 26.13 rehearsal builds**. Two reviewed pre-UUID mods were then updated in place. The observed order was Performance Stats on, Fast Intro off, Legacy: Granny on. This was not a live community submission or a production upgrade on anyone’s phone.

The signed Fast Intro stack reached control in 7.979 s on fresh entry and 3.115 s on the in-process Restart Run path. Pausing/resuming did not re-arm the intro. No achievement was granted or separately earned by this test.

The separate [preview run](../../local-game/preview-controls-26.13.json) also measured the stick on the *immediately following* sign, not just the later plain sign. This folder is device evidence. It does not by itself publish an APK, update a phone, or put any mod on the public website.

## Library from the public 26.12 player

A [separate read-only Android 14 run](https://github.com/bufferclick/1989/actions/runs/51622995765) downloaded the public **26.12** APK, verified its digest, and imported three pre-UUID packs through Android Files. It turned Fast Intro off in **26.12**, then installed the **exact 26.13 candidate** over it with `adb install -r`. No uninstall, data clear, fixture player, or private-file copying. With the network off, 26.13 opened all three mod details and showed the same IDs, versions and manifest fingerprints. Their order and states were **Performance Stats on → Fast Intro off → Legacy: Granny on**. The same job reanalysed both recordings from the tested artifact. [Inputs and measured results](upgrade-check.json).

[**Published 26.13 APK**](https://github.com/bufferclick/1989/releases/download/1989-player-v26.13/1989.apk) · [stable update feed](https://github.com/bufferclick/1989/releases/download/1989-player-v26.13/latest.json) · [publication receipt](publication.json). The [publisher](https://github.com/bufferclick/1989/actions/runs/51627401981) downloaded both public files without credentials and matched them byte-for-byte. Existing stable players use this channel, not the website catalogue, to update 1989 itself.

## Update through the public app

The [live Android 14 update](https://github.com/bufferclick/1989/actions/runs/51630293361) started with only the released **26.12** player. On entry it downloaded and verified **26.13** from GitHub. This run used **⋯ → Updates → Update** on the already-downloaded offer, **not** Check now. Android asked for confirmation, installed the update, and the player reopened as 26.13. The installed `base.apk` matched the published APK byte-for-byte. No test server, account, silent install, or `adb install -r` of the successor was used. [Result and screenshot digests](public-update.json).
