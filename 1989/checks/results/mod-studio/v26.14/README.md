# 26.14 Android — standalone stable release

[**Download the standalone Android APK**](https://github.com/bufferclick/1989/releases/download/1989-player-v26.14/1989.apk) · [public release receipt](publication.json) · [publisher and anonymous read-back](https://github.com/bufferclick/1989/actions/runs/51664738256). Only `1989.apk` and `latest.json` are release assets. The following candidate and handoff results describe the exact bytes that were published.

## Verified on the public update feeds

[Android 14 end-to-end run](https://github.com/bufferclick/1989/actions/runs/51667939108) · [Installed APK hashes, meter measurements and capture checksums](public-game.json).

| User action | What happened on the same Android 14 emulator |
| --- | --- |
| Open the public 26.13 player online, then accept the update | The app offered 26.14 without a manual check. After Android confirmation, the installed player matched the released APK. The already-installed game's SHA-256 did not change. |
| Tap **1 mod can be updated** | The production catalogue replaced Performance Stats **1.1 → 1.2** in the same library entry. Fast Intro remained off. The installed game was still byte-for-byte unchanged. |
| Add the separately downloaded No Start Credits, then **Sign Granny → Update** | Android updated the same game package with the same signer. The game contained the 26.14 renderer and only the Unity splash in its boot playlist. It reached the gameplay HUD and opened Pause. |

The bottom-left meter changed from **17 to 12 pixel rows** of text and its measured local contrast (P98) fell from **237 to 117**. It showed changing FPS and frame times during play. These are display measurements on the emulator, not a benchmark for a physical phone.

A separate [player-only run](https://github.com/bufferclick/1989/actions/runs/51666165454) also verified the automatic download and Android confirmation against the [public release bytes](public-update.json).

## Candidate and prepublication checks

[Player device check](https://github.com/bufferclick/1989/actions/runs/51653090516) · [paired clock comparison](clocks.json) · [device record](record.json) · [artifact provenance](provenance.json).

The released APK is `app.buffer.n1989.player` / 26014, with the same signer as public 26.13. APK SHA-256: `4449f7ed5a32781efc82d9d7e738dde1edaf0ee94f7d9733670387bce0591ad4`. No game, mod pack or signing material is included.

The [library capture](mod-update-badges.png) shows **UPDATE AVAILABLE** on Performance Stats and disabled Fast Intro, not on Legacy: Granny. The rehearsal applied both replacements and inspected the resulting versions and bundle IDs. Order and switches stayed the same. The signed game built with Stats 1.2 showed [changing bottom-left readings in gameplay](performance-stats.png), including [[3.0, 385.8], [2.0, 510.2]]. The second value is frame time, not network latency.

The rehearsal uses runner-owned transport. It is not a public OTA. The separate handoff tests the actual public 26.13 APK, its library and the re-signed installed game. The [four-room selector trial and room photos](../../granny-spawn-selector/trial/README.md) are separate. The selector is not in the released player.

[First handoff](handoff-first.json): the real public 26.13 player kept all three library entries during an offline Android update to these exact bytes. The two signed-game video read-backs passed. In the separate re-sign test, the new game came to the foreground but its title remained too dim to pass the stock title check. That run did **not** establish a complete game upgrade or a public OTA.

**[Completed prepublication handoff](handoff.json) · [Android run](https://github.com/bufferclick/1989/actions/runs/51658759933)**. The same candidate and real 26.13 APK passed on another empty Android 14 device. Updating 1989 left the installed game’s APK hash unchanged. Choosing **Sign Granny → Update** then replaced the same game package, under the same game signing certificate. Its installed host matched the new player's embedded renderer, not the old one. With the retained Stats **1.1** pack enabled, the meter changed from 17 to 12 glyph rows and from 237 to 117 in measured local contrast (P98). The test read changing FPS and frame time during gameplay and opened Pause. With No Start Credits also enabled, the installed playlist kept only the Unity splash entry.

This earlier test retained Stats 1.1; the public-feed run above tested the 1.2 replacement. The separate [Windows artifact read-back](../../compiler/26.14/readback.json) checked the candidate before its [public release](../../compiler/26.14/release.json).

| 26.13 game, title | Same game after re-sign, title | Re-signed game, playing |
| --- | --- | --- |
| ![5 FPS and 183.4 ms](old-meter-crop.png) | ![5 FPS and 197.4 ms](new-meter-crop.png) | ![1 FPS and 973.8 ms](new-gameplay-meter-crop.png) |

These are [unscaled, lossless luminance crops](meter-crops.json) of the same 287 × 52 rectangle. No brightness or contrast adjustment. The samples describe the test emulator, not expected phone performance.
