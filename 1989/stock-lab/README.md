# Tools I ran against Granny: Legacy Mobile 1.3.3

**Verified on the real game:** [two ROTO-driven stick placements, persistence and reset](../checks/results/mobile-1.3.3/hud-profiles/README.md) · [15-second frame comparison](../checks/results/mobile-1.3.3/hud-profiles/stock-hud-comparison.mp4?raw=1). The lab reads the packs and operates the game’s own editor. The actual title is a separate, still-negative result.

**Player-file check:** [calibrated stock outbound-client indicators, title bindings and the four chase captions](../checks/results/mobile-1.3.3/player-input-contract/README.md). No stock subtitle/audio file contract emerged.

The first question is **how input gets into the game**. These programs separate a label in an asset, a real game gesture, a changed screen, and consumption of an external file. None of them patches the APK, edits private state, makes purchases, or puts another app over the title.

| Tool | Input → output |
|---|---|
| [`ui_contract.py`](ui_contract.py), [`plain_scenes.py`](plain_scenes.py), [`text_labels.py`](text_labels.py), [`widget_map.py`](widget_map.py) | Hash-pinned APK → bounded menu/label/slider facts. Keeps descriptors and short relevant labels, not game code or media. [What actually draws the title](../checks/results/mobile-1.3.3/title-map/README.md). |
| [`player_guides.py`](player_guides.py) | Names of packaged `TextAsset` documents in selected standard banks → inspect only short, conventionally named player guides for input wording. No guessed external paths. |
| [`interaction.py`](interaction.py) | Screen-checked player touches on a clean API 34 emulator → [original foreground captures during both Shop holds and inside the stick editor](../checks/results/mobile-1.3.3/held-controls/README.md). |
| [`title_nodes.py`](title_nodes.py) | The mapped title image and separate legacy label → real tap/hold captures. A Play → Options tap in the same installation checks that ordinary UI inputs work. |
| [`layout_experiment.py`](layout_experiment.py), [`layout_vision.py`](layout_vision.py) | [Two actual ROTO 1 packs](packs/README.md) → placement in the game's own editor, followed by an independent round-disk measurement on its resumed HUD and Reset. **The runner**, not stock, reads these packs. A green preview alone doesn't pass. |
| [`stick_pack.py`](stick_pack.py), [`verify_layout.py`](verify_layout.py) | Build and validate data-only ROTO stick packs; independently check game identity, both payloads, measured displacement, persistence result and Reset from the collected device evidence. |
| [`collect.py`](collect.py) | Finished run + expected full source commit → allowlisted evidence with the review job, artifact, Git blob and SHA-256 checked. Refuses an existing output folder. |

**Reproduction.** The [read-only workflow](../../.github/workflows/1989-ui-contract.yml) takes UnityPy 1.25.4 on Python 3.11. To run offline with the exact original APK and those dependencies: `python 1989/stock-lab/ui_contract.py /path/to/original.apk /new/report.json`. Run the parser fixtures with `python -m unittest discover -s 1989/stock-lab -p test_contract.py -v`; the fixtures don't require the APK. The separate [device workflow](../../.github/workflows/1989-stock-lab.yml) checks `experiment.json`, boots a disposable emulator, verifies package/version/signer/bytes/hash and acts only on matched stock screens. Don't run the driver against a personal phone. No game APK or signing key is included here.

**Device result for the original target:** [real title before, during, after, and working Play control](../checks/results/mobile-1.3.3/title-touch/README.md). Both title elements stayed display-only for the tested gestures. The separate [packaged-help search](../checks/results/mobile-1.3.3/title-map/README.md) found no named player-file guide in its bounded scan.
