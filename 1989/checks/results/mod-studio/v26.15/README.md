# 26.15 player and authoring checks

The [published Android app](https://github.com/bufferclick/1989/releases/tag/1989-player-v26.14) is **26.14**. A result on this page is not a release tag, an OTA, or a change to the public catalogue.

| What was tested | Result |
| --- | --- |
| [Offline author guide](../../../../../1989roto/Ai%20knowledge.readme) · [device run](https://github.com/bufferclick/1989/actions/runs/51676194403) · [measurements](guide-only.json) | Starting with just the guide’s file blocks and standard Python, the test built a Practice mod. Rebuilding the *same project* retained its UUID and matched the regular compiler byte-for-byte. The unmodified public **26.14** player imported it through Files. The game’s Shop showed **0 → 25** after one press; toggling the meter in play displayed changing frame times. Disabling the mod and signing an update removed the menu. The Shop still showed **25**. This does not establish support for effects outside the documented slots. |
| [Windows build](https://github.com/bufferclick/1989/actions/runs/51674859732) · [receipt](compiler.json) | The portable candidate EXE built the editable selector project with its room data, manifest, `1-4` library icon and bundle UUID intact. The **released** 26.14 Windows editor predates this slot. |
| [Two Unity splash experiments](unity-splash-attempts.json) | The wordmark remained in both stock-positive cold-launch comparisons: with the Unity splash settings off, and with the Android application splash flag also confirmed off. Neither experiment was kept as a new mod capability. |
| [Supported startup behavior](https://github.com/bufferclick/1989/actions/runs/51676194409) · [measurements](startup.json) | In the Android preview using the retained two-credit recipe, the DVloper and OmGi slides appeared only in stock. The Unity wordmark appeared in **both** recordings; both reached the title. |
