# Signed game checks after 26.23 (development, not a release)

## Adjacent Mod Menu and title frames

`library.jpg` and `uncovered.jpg` are plain resized JPEGs from `browser-before-close.png` and `browser-uncovered.png` in [the signed menu test](https://github.com/bufferclick/1989/actions/runs/53154165948/job/164599904265). The test tapped Close between the two captures. The door frame, figure, walls and floor can be seen behind the library; the original title lettering and buttons return only in the uncovered view. [Frame review and original hashes](https://github.com/bufferclick/1989/actions/runs/53155425597).

The original test **failed** to recognize enough same-position tile matches in the library. A fixed wide stride crossed the lettering on the installed rows. The regression test searches inside the same interior, accepts only nonoverlapping matches of the same size and contrast, and still requires separate rows and columns. Neither visible rows, a shared border, a background colour, four matches on one feature nor new frame timestamps alone suffice. This comparison does not measure transition performance or claim that a later APK has passed.

## What the signed trials actually established

[Selected original measurements](signed-trials.json), all on `3817a75`:

| Trial | Result on the installed rehearsal |
|---|---|
| [Cold start, with Stats and with zero mods](https://github.com/bufferclick/1989/actions/runs/53154166091/job/164599904741) | Both recordings contained the caption. In each new PID it cleared at 4,500 ms, **before** the confirmed title and first DOWN. One Play tap reached Options at 13.264 s / 11.763 s from launch, respectively. At six samples/s the stock Unity wordmark matched nine frames; the two signed recordings matched zero. This does not measure physical-device load time. |
| [Both GSS actors](https://github.com/bufferclick/1989/actions/runs/53154165931/job/164599904119) | Paid the five local coins in the stock Shop, enabled the actual Grandpa slider, confirmed Granny checked, and matched both agents on all five pairs across process restarts. Item Preset stayed put; the mod-off re-sign removed the selector. The four measured Grandpa locations correspond to the [landmark table](../../../../gss-check/README.md), **not** a proof that start 4 is in a sewer. |
| [Standalone and combined touch mods](https://github.com/bufferclick/1989/actions/runs/53154165960/job/164599904270) | Both visible faces moved on stationary DOWN and restored on CANCEL. With the left zone alone the thumb moved from (209,522) to (491,568); with the combined right zone it moved to (1008,533). Separate button/first-look ownership was observed. **The whole run failed** the later held-centres check during simultaneous walking, look and crouch. The [retained PNGs](https://github.com/bufferclick/1989/actions/runs/53156113836/job/164605963925) show the first capture still at (209,521); it reached (209,497) before crouch, stayed there in every look capture and released at (209,522). The first post-click capture still showed standing. These do not prove continued world movement after the posture changed. |

The GSS marker cameras exist only in the paired diagnostic build. These are branch results, not a claim that the public 26.23 download contains the changes.
