# What appeared while the player was still holding the control?

**Locked Shop card:** on standalone, unmodified Granny: Legacy Mobile 1.3.3, the [artwork sample at 2.70 s](music-art-held.png) and the [caption sample at 2.44 s](music-caption-held.png) both show Shop page **2/4**, zero coins, and the Custom Chase Music Option for four coins. Each Android touch lasted seven seconds; the captures completed while the press was still active. Neither held frame shows a tooltip, instructions or file selector. The [released caption](music-caption-released.png) is still the Shop. No Buy press. This doesn't say what a normally unlocked option can do; the [separate static result](../title-map/README.md) does identify a slider.

**Control editor:** from the [real gameplay HUD](real-hud.png), gear → Controls Positioning led to [Controls Management](chooser.png). Selecting its purple movement-stick icon opened [this actual editor](stick-editor.png), which says **“Press any spot on the screen for the current UI and \*SHAKE\* to Save.”** There is a bright green placement marker. That's an actionable touch instruction, not a layout-file format. No destination was deliberately set, saved, or measured on resumed gameplay **in this run**.

The APK has 11 non-directory entries under `assets/`; the [loose-name check](record.json) found no small conventional player guide there, but did see the standard `data.unity3d` container. This is not a search of every piece of UI or guide text in that container.

[API 34 device run](https://github.com/bufferclick/1989/actions/runs/51333375719) · [all before/during/after frames](https://github.com/bufferclick/1989/actions/runs/51333375719/artifacts/17662668640) · [action timings, release SHA-256 and verified signer](record.json) · [reviewed files and digests](provenance.json).

**Completed follow-up:** [two different ROTO-driven placements on the resumed stock HUD, A after a cold launch, and Reset](../hud-profiles/README.md). The external test driver reads the packs; the game receives ordinary gestures.
