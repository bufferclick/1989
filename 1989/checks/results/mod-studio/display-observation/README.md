# Performance Stats: what actually appeared on the display

| First title capture | Later title capture, same signed game |
|---|---|
| ![9.3 FPS, 108.1 ms](game-two.png) | ![9.9 FPS, 101.0 ms](last-frame.png) |

These are top-right **crops from the actual Android screenshots**, not a mock-up or an FPS estimate made by counting video frames. The hardware-composited texture received game images; the label uses their producer timestamps. `ms` is mean **milliseconds per displayed game frame**. The FPS setting, display refresh rate, ping, and touchscreen latency are different quantities.

The first experiment without hardware composition reached both HUDs but showed only dashes. The [next run](https://github.com/bufferclick/1989/actions/runs/51450569676) drew the numbers above, yet **failed** its first automated meter check: no changing numeric label was recovered by the idle/accessibility loop. It did not reach the FOV update check. Independently reading its two archived PNGs with OCR recovered the numbers shown here. [Coordinates and original digests](record.json). The [subsequent Android 14 run](../v26.12/README.md) separately checked active gameplay, ordinary input and the non-default FOV after Android Update. These menu readings do not measure Fast Intro’s frame rate.
