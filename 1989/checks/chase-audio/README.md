# Audio controls for the Custom Chase Music lead · not a verified stock mod

The [stock 1.3.3 shop](../results/mobile-1.3.3/catalog-pages/shop-2.png) names a **Custom Chase Music Option**, but its listing alone does not specify whether it accepts *any* player file. These are two original raw audio samples to distinguish a real file import from a built-in track. No game audio was used. A [read-only inspection of the separate Options widget](../results/mobile-1.3.3/title-map/README.md) found a slider labelled `Chase Music (default)`, with an authored whole-number range 0–3. The [follow-up](../results/mobile-1.3.3/player-input-contract/README.md) found the four named captions: default, 1.7.9.3, Granny 2 and Granny 3. These are evidence for built-in choices, not an audio import.

| File | Audible signature |
|---|---|
| [Lantern-Rise.wav](Lantern-Rise.wav) | Three quiet **ascending** notes, then silence |
| [Lantern-Fall.wav](Lantern-Fall.wav) | Three quiet **descending** notes, then silence |

Both are 2-second, mono 22,050 Hz PCM16 WAV. Generate identical copies using `python3 make_probes.py /new/output/folder`. Never rename them to `.roto`; ROTO 1 admits PNG/JSON/TXT, not audio.

**Only if the feature is already unlocked normally:** open its own instructions. If it offers a local-file picker **and accepts WAV**, select Rise there. Compare the ordinary chase sound, Rise, Fall and finally restored default under the same chase trigger. Record the actual in-game audio, not playback in Files or a companion. If the option only lists built-in tracks, record the choices and stop; a changed setting doesn't prove custom audio. If it asks for another format or gives an exact public folder, record that instruction first rather than guessing. No need to spend coins just to try these files, share saves or access app-private storage. No successful stock audio playback is claimed.
