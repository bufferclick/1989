# A reproducible change on the real stock HUD

**Two authored `.roto` inputs moved the gameplay stick to two different positions. Position A survived a cold game launch, and the game's own Reset restored the original.** This worked by having the **lab driver** read each pack and operate the game's built-in tap-and-shake editor. **Granny did not read the archive.** This is not a plug-and-play phone import, a subtitle mod, a modified game APK, or a change to the daily Android manager.

[15-second comparison](stock-hud-comparison.mp4?raw=1) — five actual gameplay screenshots, three seconds each, with labels **outside** the game. It's a review of captures, not a video of the gestures. The original 1440 × 720 PNGs are below.

| State in one stock installation | Authored tap (x, y) | Stick center measured on the resumed HUD¹ |
|---|---:|---:|
| [Original](01-original.png) | — | (209, 522) |
| [A: Left-Middle.roto](02-profile-a.png) | (397, 441) | (414, 462) |
| [Cold launch → enter gameplay again](cold-between.png) | No new input to the editor | (414, 462) |
| [B: Low-Middle.roto](03-profile-b.png) | (537, 527) | (554, 548) |
| [Stock Reset → Back → Resume](04-restored.png) | Reset control | (209, 522) |

¹ Full-resolution [independent measurement](independent-check.json): the B−A displacement is **140 px right, 86 px down**, exactly the difference in the two input files. The editor tap and the displayed stick center are not the same coordinate. The driver's separate four-pixel-grid estimator was within one pixel per axis. Neither measurement counts the green placement preview as gameplay.

## Who consumed what?

1. The [ROTO compiler and bounded parser](../../../../stock-lab/stick_pack.py) produced and verified [two 548-byte archives](../../../../stock-lab/packs/README.md). Each has one 73-byte `overlay/hud/stick-tap.json`. The loader verifies the ROTO manifest, declared size and SHA-256 before interpreting the two coordinates. There are no game images, labels, executable scripts or arbitrary input commands in either pack.
2. The [test driver](../../../../stock-lab/layout_experiment.py) installed the **unchanged** 1.3.3/code 1 APK on a fresh API 34 emulator. It matched the visible gear, Controls Positioning, and the movement-stick icon. It placed the stick and used the virtual accelerometer for the game's [visible “SHAKE to Save” instruction](../held-controls/stick-editor.png), then restored the sensor baseline. For each result it left the editor and measured the actual white stick on the foreground gameplay screen.
3. The captured game is `com.OmegaMegaGigalIntel.GrannyLegacy`. The APK SHA-256 is `1ae4c210feedbbb12aab7341bc8b3f5a5ad73f887d2d60e97409346c4160844c`, verified signer `d3c47cabef7a88f5f80298d37e3579acc91aeb7b96755263cc21602e70d12211`. No 1989 app, Lantern Room, account, purchase, game-private write or overlay window was involved. **It was the game's existing setting that persisted**, not an externally installed reader.
4. After collecting the originals, [`verify_layout.py`](../../../../stock-lab/verify_layout.py) independently checked frame digests, game identity, two pack hashes and contents, foreground HUD witnesses, actual placement taps, and the reversal. Its pixel measurement uses full-resolution horizontal and vertical bright-disk runs rather than the device program's connected component fit. It can replay the check offline with just this repo and Pillow.

[Device run](https://github.com/bufferclick/1989/actions/runs/51338365615) · [full run artifact including editor previews](https://github.com/bufferclick/1989/actions/runs/51338365615/artifacts/17666220645) · [actions, conditions, package and pack fingerprints](record.json) · [verified handoff](provenance.json). The review clip's SHA-256 is `c488aa55d28c3ed5495c7406cbf57b251399551f9816a6a4c0039998302489f6`.

## What the failed runs changed

- [First attempt](https://github.com/bufferclick/1989/actions/runs/51334959212): the Game Tips guard did not match. No layout observation. The next driver waited for actual screen transitions instead of assuming Tips was ready within twenty seconds.
- [Second attempt](https://github.com/bufferclick/1989/actions/runs/51335939042): A moved on the real HUD. The screen after the second selection was back in the chooser, not the required bright green placement mode. This didn't complete the A/B/reset test. The next procedure separated the two edits with a fresh game process and explicitly checked what survived.
- [Complete raw-JSON control](https://github.com/bufferclick/1989/actions/runs/51337053859): both positions and reset worked **before** packaging. [Raw control record](raw-control/record.json) · [provenance](raw-control/provenance.json) · [original frames](https://github.com/bufferclick/1989/actions/runs/51337053859/artifacts/17664123143). The separate successful ROTO run above consumed the manifest-checked archives, not these loose JSON files.

**Title gate is still separate:** the [real title](../title-map/README.md) contains a packaged GRANNY image and a separate TMP `LEGACY` label. [Direct touches](../title-touch/README.md) did not expose an editor. The earlier [File Desk trial](../file-desk/README.md) had zero document opens and no added line. Working stock control placement is not evidence that stock loads `overlay/menu/subtitle.txt`.
